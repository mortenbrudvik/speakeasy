"""Turn a text file into a voice message (MP3) with Kokoro, offline, on the CPU.

    python -I speak.py <text-file> <out.mp3> [--persona NAME] [--voice V] [--speed S] [--play]
    python -I speak.py <text-file> --estimate [--persona NAME]
    python -I speak.py <text-file> --show-phonemes [--persona NAME]
    python -I speak.py --preview NAME          a short sample of a persona, played
    python -I speak.py --list                  the personas

Each non-empty line of the text file is spoken as one paragraph, with a short pause after it.
Before the voice sees the text, spoken forms are applied (pronunciation/spoken.txt, the persona's,
the project's .speakeasy/spoken.txt, then %LOCALAPPDATA%\\speakeasy\\spoken.txt); after it is
turned into phonemes, IPA fixes (the same layers, lexicon.txt). The project's .speakeasy folder is
the nearest one from the current folder up. Every message is brought to the
same loudness. The model lives in %LOCALAPPDATA%\\speakeasy (scripts/setup.ps1); ffmpeg must be on PATH.
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # -I leaves the script's folder out
import speakeasy_text as st  # noqa: E402

PAUSE_SECONDS = st.PAUSE_SECONDS
LOUDNESS = 'loudnorm=I=-16:TP=-1.5:LRA=11'  # the same loudness for every persona


def phonemize(paragraphs, lang, ipa):
    from kokoro_onnx.tokenizer import Tokenizer
    tokenizer = Tokenizer()
    out = []
    for text in paragraphs:
        ph = tokenizer.phonemize(text, lang)
        for said, wanted in ipa:
            ph = ph.replace(said, wanted)
        out.append(ph)
    return out


def render(phonemes, voice, speed, persona, models, out):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is not on PATH (winget install Gyan.FFmpeg)')
    kokoro = Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))
    parts, rate = [], 24000
    for ph in phonemes:
        samples, rate = kokoro.create(ph, voice=voice, speed=speed, is_phonemes=True)
        parts += [samples, np.zeros(int(rate * PAUSE_SECONDS), dtype=samples.dtype)]

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = pathlib.Path(tmp) / 'speech.wav'
        sf.write(wav, np.concatenate(parts), rate)
        chain = ','.join(f for f in [persona['filter']] if f) or 'anull'
        if persona['noise']:
            graph = (f'[0:a]{chain}[v];anoisesrc=color=pink:amplitude={persona["noise"]}:sample_rate={rate}[n];'
                     f'[v][n]amix=inputs=2:duration=first:normalize=0,{LOUDNESS}[out]')
        else:
            graph = f'[0:a]{chain},{LOUDNESS}[out]'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-filter_complex', graph,
                        '-map', '[out]', '-ar', str(rate), '-c:a', 'libmp3lame', '-q:a', '3', str(out)],
                       check=True)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                            str(out)], capture_output=True, text=True)
    return float(probe.stdout.strip() or 0)


def main():
    sys.stdout.reconfigure(encoding='utf-8')  # IPA and persona text do not fit a Windows code page
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('text_file', type=pathlib.Path, nargs='?')
    p.add_argument('out', type=pathlib.Path, nargs='?')
    p.add_argument('--persona', default='plain')
    p.add_argument('--voice', help='a Kokoro voice, e.g. af_heart, am_onyx, bm_george (overrides the persona)')
    p.add_argument('--speed', type=float, help='0.5 to 2.0 (overrides the persona)')
    p.add_argument('--play', action='store_true', help='open the MP3 in the default player when it is made')
    p.add_argument('--estimate', action='store_true', help='print the rough length, and stop')
    p.add_argument('--show-phonemes', action='store_true', help='print what the voice will say, and stop')
    p.add_argument('--preview', metavar='NAME', help="speak and play the persona's sample line")
    p.add_argument('--list', action='store_true', help='list the personas')
    p.add_argument('--spoken', type=pathlib.Path, help='your spoken forms (default %%LOCALAPPDATA%%\\speakeasy\\spoken.txt)')
    p.add_argument('--lexicon', type=pathlib.Path, help='your IPA fixes (default %%LOCALAPPDATA%%\\speakeasy\\lexicon.txt)')
    p.add_argument('--project', type=pathlib.Path,
                   help="a project's .speakeasy folder (default: the nearest one from here up)")
    p.add_argument('--models', type=pathlib.Path, default=st.HOME / 'models')
    a = p.parse_args()

    personas = st.load_personas()
    if a.list:
        for name, pe in personas.items():
            print(f'{name:18} {pe.get("description", "")}  [{pe["voice"]}, speed {pe["speed"]}]')
        return
    name = a.preview or a.persona
    if name not in personas:
        sys.exit(f'no persona {name!r}; there are: {", ".join(personas)}')
    persona = personas[name]
    voice = a.voice or persona['voice']
    speed = a.speed or persona['speed']
    lang = 'en-gb' if voice.startswith('b') else 'en-us'

    if a.preview:
        paragraphs = [persona.get('sample') or 'This is a sample of this voice.']
        out = st.HOME / 'previews' / f'{name}.mp3'
        a.play = True
    else:
        if not a.text_file:
            p.error('a text file is needed (or --preview / --list)')
        paragraphs = [l.strip() for l in a.text_file.read_text(encoding='utf-8').splitlines() if l.strip()]
        if not paragraphs:
            sys.exit(f'{a.text_file} has no text')
        out = a.out
        if not out and not (a.show_phonemes or a.estimate):
            p.error('an output .mp3 is needed')

    project = a.project or st.find_project()
    spoken = st.load_spoken(persona, a.spoken, project)
    said = [st.to_spoken(x, spoken) for x in paragraphs]
    phonemes = phonemize(said, lang, st.load_ipa(persona, a.lexicon, project))
    if project and a.show_phonemes:
        print(f'(project pronunciations: {project})\n')
    if a.estimate:
        words = sum(len(x.split()) for x in paragraphs)
        print(f'about {st.estimate_seconds(phonemes, voice, speed):.0f} s ({words} words, persona {name})')
        return
    if a.show_phonemes:
        for text, s, ph in zip(paragraphs, said, phonemes):
            print(text + (f'\n  said as: {s}' if s != text else '') + f'\n  {ph}\n')
        return

    seconds = render(phonemes, voice, speed, persona, a.models, out)
    print(f'{out} ({seconds:.1f} s, persona {name}, voice {voice})')
    if a.play:
        os.startfile(out)


if __name__ == '__main__':
    main()
