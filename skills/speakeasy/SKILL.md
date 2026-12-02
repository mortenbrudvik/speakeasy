---
name: speakeasy
description: Make a spoken voice message (an MP3) from text with a local voice and a persona (plain, chicago-gangster, newsreel, noir-detective, butler, or the user's own), let the user listen, and on their go-ahead send it in a Microsoft Teams chat. Use when asked for a voice message, voice note, audio greeting, "say it out loud", "record a message for <someone>", a message "in the gangster voice" or another persona, or to preview or list the voices.
---

# speakeasy: voice messages

You write what is said, a local voice (Kokoro-82M, offline) speaks it into an MP3 in a persona's
voice, the user listens, and only then does it go anywhere.

`<plugin>` below is this plugin's folder (`${CLAUDE_PLUGIN_ROOT}`; the folder two levels above this
file). The voice lives in `%LOCALAPPDATA%\speakeasy`. `<speak>` stands for
`%LOCALAPPDATA%\speakeasy\venv\Scripts\python.exe -I <plugin>/scripts/speak.py`.

## 1. Check the voice is set up

`%LOCALAPPDATA%\speakeasy\venv\Scripts\python.exe` and `%LOCALAPPDATA%\speakeasy\models\` must
exist. If not, run `pwsh -NoProfile -File <plugin>/scripts/setup.ps1` (downloads about 350 MB; tell
the user first). It also needs `ffmpeg` on PATH.

## 2. Pick the persona and read it

- Personas are Markdown files: the starter set in `<plugin>/personas/`, the user's own in
  `%LOCALAPPDATA%\speakeasy\personas\` (same name: the user's wins). `<speak> --list` lists them.
- Take the persona from the request ("gangster" → `chicago-gangster`, "like an old newsreel" →
  `newsreel`). Default: `plain`. If the user wants to hear the choices, `<speak> --preview NAME`
  plays a short sample.
- **Read the persona's file before writing.** Its guide says how that character talks, what to
  avoid, and gives examples. Follow it; the voice and the sound come from its front matter.

## 3. Write the script

- Ask nothing you can settle yourself. Take the recipient and the purpose from the request.
- Write for the ear: short sentences, one thought per line. Each line becomes a paragraph with a
  short pause after it. Keep it under about 90 seconds (roughly 200 words) unless asked otherwise.
- Introduce yourself as Claude when the listener may not expect a voice from you.
- Drop URLs, emails and code; put those in the text that goes with the audio.
- Numbers, versions, times, prices and common abbreviations are made speakable for you (2.7.0,
  v2.7, #8246, 9:30, $9, CLI, FAQ, C#, e.g.). Write them normally.
- Save it as a UTF-8 text file in the session's scratchpad (or a temp folder), named after its
  purpose, e.g. `checkin.txt`.

## 4. Speak it

```
<speak> <text-file> --estimate --persona NAME          rough length, before rendering
<speak> <text-file> <out.mp3> --persona NAME --play    render it and open it in the player
```

- `--voice` and `--speed` override the persona (voices such as `af_heart`, `am_onyx`,
  `am_michael`, `bf_emma`, `bm_george`).
- A word said wrong: run with `--show-phonemes`, which prints the text as said and its IPA. Fix it
  in one of two layers, only with the user's agreement (both apply to every message):
  - a spoken form, the easy one: a line `written => said` in
    `%LOCALAPPDATA%\speakeasy\spoken.txt`, e.g. `Qure => cure` (it said "kwerra"). Letters said one
    by one take hyphens, with `eh` for the letter A (`QA => Q-eh`).
  - an IPA fix, the exact one: a line `<what it says> <what is wanted>` in
    `%LOCALAPPDATA%\speakeasy\lexicon.txt`.

  A word that belongs to a project (its product, its people) goes in the project's own
  `.speakeasy/spoken.txt` or `.speakeasy/lexicon.txt` instead, checked in, so everyone working
  there gets it. speak.py uses the nearest `.speakeasy` folder from the current folder up; the
  user's files still win over it.

  Check the word at the start, middle and end of a sentence: the voice reads short words
  differently at the end of a clause.

## 5. The user listens first. Always.

Give the full path of the MP3 and its length, and show the script. Stop there. Nothing is sent,
posted or uploaded until the user says so in chat for this message. A rewrite means a new render
and a new listen.

## 6. Send it in Teams (only on the user's go-ahead)

Use the Helmsman plugin's tools (load its `using-helmsman` skill). Teams'
labels follow its language, so find controls by role and position, not only by English names.

1. Find the Teams window (process `ms-teams`). If the session is locked (`SessionLocked`), stop and
   say so; do not retry.
2. Open the recipient's chat from the chat list. Check the window title names that person before
   going on. If there are two people with that name, ask.
3. Click the compose box and type a short line to go with the audio (the same persona; links go
   here). Use `type_text` with the unicode method.
4. Attach the MP3: the paperclip button in the compose box, then the menu item to upload from this
   device, then fill the Open dialog with `file_dialog`.
   - Click the paperclip with the mouse, at its click point. Pressing it through accessibility
     (an element action) does nothing: the menu does not open.
   - The Open dialog belongs to Teams' embedded browser (process `msedgewebview2`), not to
     `ms-teams`, so waiting for an `ms-teams` dialog times out. Find it among the windows the
     Teams window owns (`get_owned_windows`), and pass its handle to `file_dialog`.
   - Wait until the attachment shows as uploaded (its name, with 100%) before going on.
5. Capture the window and check the draft: right chat, text, the MP3 attached. Then press Send and
   capture again to confirm it was sent.

Report what was sent, to whom and when. If the user only wanted the file, stop after step 5.

## Making a persona

Copy a starter persona to `%LOCALAPPDATA%\speakeasy\personas\<name>.md` and change it. Front
matter: `description`, `voice`, `speed`, and optionally `filter` (an ffmpeg audio filter chain),
`noise` (a pink-noise level, e.g. 0.004) and `sample` (the line `--preview` speaks). The body is
the writing guide and must have an `## Avoid` section. A fenced `spoken` or `ipa` block in it adds
pronunciations for that persona only. Preview it before using it.

## Rules

- No sending, posting or uploading without the user's go-ahead for that message.
- The voice is synthetic. Never present it as a real person's voice, imitate a real person, or make
  a persona of one.
- A persona is a gentle parody: no real threats, slurs or famous lines.
- Don't put passwords, keys or other secrets in a message.
