# speakeasy

A Claude Code plugin for voice messages. Ask Claude for one ("send Alex a voice message, gangster
style, and ask how the review is going") and it:

1. writes the script,
2. speaks it into an MP3 with a local voice ([Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M),
   offline, on the CPU),
3. stops so you can listen,
4. and only when you say so, sends it in a Microsoft Teams chat with a short text.

Two styles to start with: **plain** (a warm, natural voice) and **gangster** (a 1930s movie mobster
on a telephone line, see).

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

Requirements: Windows, Python 3.10 to 3.13 (what kokoro-onnx supports), `ffmpeg` on PATH (`winget install Gyan.FFmpeg`).
Sending in Teams also needs the
[windows-app-manager](https://github.com/mortenbrudvik/WindowsAppManagerMcp) plugin and the Teams
desktop app.

## Use it without Claude

```
%LOCALAPPDATA%\speakeasy\venv\Scripts\python.exe -I scripts/speak.py message.txt message.mp3 --style gangster
```

Each line of `message.txt` is spoken as a paragraph. Options: `--voice` (e.g. `af_heart`,
`am_onyx`, `bm_george`), `--speed`, `--show-phonemes`.

## Words it says wrong

Run with `--show-phonemes` to see the IPA the voice uses, then add a line
`<what it says> <what you want>` to `%LOCALAPPDATA%\speakeasy\lexicon.txt`.

## Licenses

speakeasy is MIT. Kokoro-82M is Apache-2.0; the model files are downloaded from the
[kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) releases and checked by their SHA-256.
