# speakeasy

A Claude Code plugin for voice messages. Ask Claude for one ("send Sam a voice message, gangster
style, and ask how the review is going") and it:

1. writes the script in a persona's way of talking,
2. speaks it into an MP3 with a local voice ([Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M),
   offline, on the CPU) and the persona's sound,
3. stops so you can listen,
4. and only when you say so, sends it in a Microsoft Teams chat with a short text.

## Personas

| Persona | Sounds like |
|---|---|
| `plain` | Friendly and professional, a natural voice with no effects. The default. |
| `chicago-gangster` | A 1930s movie mobster on a telephone line. Friendly menace, all bark. |
| `newsreel` | A 1940s newsreel announcer over an old radio. Everything is big news. |
| `noir-detective` | A hard-boiled private eye narrating to himself. Slow, low, rain on the window. |
| `butler` | A very correct English butler in a small, panelled room. Impeccably polite. |

Each persona is one Markdown file: the voice, speed and sound in its front matter, and a writing
guide Claude follows. Make your own in `%LOCALAPPDATA%\speakeasy\personas\` (copy one and change
it; yours wins over a starter persona with the same name).

## Install

In Claude Code:

```
/plugin marketplace add mortenbrudvik/speakeasy
/plugin install speakeasy@speakeasy-marketplace
```

Then set up the voice once (about 350 MB, in `%LOCALAPPDATA%\speakeasy`):

```
pwsh -NoProfile -File <plugin folder>/scripts/setup.ps1
```

Claude runs this for you the first time if it's missing.

Requirements: Windows, Python 3.10 to 3.13 (what kokoro-onnx supports), `ffmpeg` on PATH
(`winget install Gyan.FFmpeg`). Sending in Teams also needs the
[windows-app-manager](https://github.com/mortenbrudvik/WindowsAppManagerMcp) plugin and the Teams
desktop app.

## Use it without Claude

With `speak` standing for `%LOCALAPPDATA%\speakeasy\venv\Scripts\python.exe -I scripts/speak.py`:

```
speak --list                                        the personas
speak --preview newsreel                            hear a persona's sample
speak message.txt --estimate --persona butler       rough length
speak message.txt message.mp3 --persona butler --play
```

Each line of `message.txt` is spoken as a paragraph. `--voice` (e.g. `af_heart`, `am_onyx`,
`bm_george`) and `--speed` override the persona. Every message comes out at the same loudness.

## Pronunciation

Before the voice sees the text, numbers and symbols are made speakable (2.7.0, v2.7, #8246, 9:30,
$9) and spoken forms are applied: `pronunciation/spoken.txt` (CLI, FAQ, QA, C#, .NET, e.g., ...),
then the persona's, the project's, then yours. Short abbreviations that look like a word are spelled out with
hyphens, because the voice reads "CLI" at the end of a sentence as "kly".

A word it says wrong: run with `--show-phonemes` to see the text as said and its IPA. Then either

- add `written => said` to `%LOCALAPPDATA%\speakeasy\spoken.txt` (e.g.
  `Qure => cure`; letters one by one with hyphens and `eh` for A: `QA => Q-eh`), or
- add `<what it says> <what you want>` in IPA to `%LOCALAPPDATA%\speakeasy\lexicon.txt`.

Words that belong to a project, such as its product name, go in a `.speakeasy` folder in the
project, checked in: `.speakeasy/spoken.txt` and `.speakeasy/lexicon.txt`, in the same formats.
speak.py uses the nearest `.speakeasy` folder from the current folder up (or `--project DIR`);
your own files still win over it.

## Tests

`python -m unittest discover tests` (any Python 3.10+, no voice needed).

## Licenses

speakeasy is MIT. Kokoro-82M is Apache-2.0; the model files are downloaded from the
[kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) releases and checked by their SHA-256.
