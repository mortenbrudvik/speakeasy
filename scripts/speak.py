"""Turn a text file into a voice message (MP3) with Kokoro, offline, on the CPU.

    python -I speak.py <text-file> <out.mp3> [--style plain|gangster] [--voice V] [--speed S]
                       [--lexicon FILE] [--show-phonemes]

Each non-empty line of the text file is spoken as one paragraph, with a short pause after it.
The model lives in %LOCALAPPDATA%\\speakeasy (scripts/setup.ps1 puts it there); ffmpeg must be on
PATH for the MP3 and the style's sound filter.
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from kokoro_onnx.tokenizer import Tokenizer

HOME = pathlib.Path(os.environ.get('LOCALAPPDATA', pathlib.Path.home())) / 'speakeasy'

# A style is a voice, a speed and an ffmpeg sound filter applied after Kokoro.
STYLES = {
    'plain': {'voice': 'af_heart', 'speed': 1.0, 'filter': None},
    # A 1930s movie mobster on a telephone line: a bit lower, a bit faster, narrow band.
    'gangster': {
        'voice': 'am_onyx',
        'speed': 1.0,
        'filter': 'asetrate=24000*0.94,aresample=24000,atempo=1.04,highpass=f=250,'
                  'lowpass=f=3800,acompressor=threshold=-18dB:ratio=3,volume=1.6',
    },
}
PAUSE_SECONDS = 0.35


def read_lexicon(path):
    """Lines of `<what Kokoro says> <what is wanted>`, both in IPA; `#` starts a comment."""
    pairs = []
    if path and path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.split('#', 1)[0].strip()
            if line:
                said, wanted = line.split()
                pairs.append((said, wanted))
    return pairs


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('text_file', type=pathlib.Path)
    p.add_argument('out', type=pathlib.Path)
    p.add_argument('--style', choices=STYLES, default='plain')
    p.add_argument('--voice', help='a Kokoro voice, e.g. af_heart, am_onyx, bm_george (overrides the style)')
    p.add_argument('--speed', type=float, help='0.5 to 2.0 (overrides the style)')
    p.add_argument('--lexicon', type=pathlib.Path, default=HOME / 'lexicon.txt')
    p.add_argument('--models', type=pathlib.Path, default=HOME / 'models')
    p.add_argument('--show-phonemes', action='store_true', help='print what Kokoro will say, and stop')
    a = p.parse_args()

    style = STYLES[a.style]
    voice = a.voice or style['voice']
    speed = a.speed or style['speed']
    lang = 'en-gb' if voice.startswith('b') else 'en-us'
    lexicon = read_lexicon(a.lexicon)
    paragraphs = [line.strip() for line in a.text_file.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not paragraphs:
        sys.exit(f'{a.text_file} has no text')

    tokenizer = Tokenizer()
    phonemes = []
    for text in paragraphs:
        ph = tokenizer.phonemize(text, lang)
        for said, wanted in lexicon:
            ph = ph.replace(said, wanted)
        phonemes.append(ph)
    if a.show_phonemes:
        sys.stdout.reconfigure(encoding='utf-8')  # IPA does not fit a Windows code page
        for text, ph in zip(paragraphs, phonemes):
            print(f'{text}\n  {ph}\n')
        return

    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is not on PATH (winget install Gyan.FFmpeg)')
    kokoro = Kokoro(str(a.models / 'kokoro-v1.0.onnx'), str(a.models / 'voices-v1.0.bin'))
    parts, rate = [], 24000
    for ph in phonemes:
        samples, rate = kokoro.create(ph, voice=voice, speed=speed, is_phonemes=True)
        parts += [samples, np.zeros(int(rate * PAUSE_SECONDS), dtype=samples.dtype)]

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = pathlib.Path(tmp) / 'speech.wav'
        sf.write(wav, np.concatenate(parts), rate)
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav)]
        if style['filter']:
            cmd += ['-af', style['filter']]
        cmd += ['-c:a', 'libmp3lame', '-q:a', '3', str(a.out)]
        subprocess.run(cmd, check=True)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                            str(a.out)], capture_output=True, text=True)
    seconds = float(probe.stdout.strip() or 0)
    print(f'{a.out} ({seconds:.1f} s, voice {voice}, style {a.style})')


if __name__ == '__main__':
    main()
