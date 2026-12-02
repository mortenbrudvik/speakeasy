---
name: speakeasy
description: Make a spoken voice message (an MP3) from text with a local voice, let the user listen, and on their go-ahead send it in a Microsoft Teams chat. Use when asked for a voice message, voice note, audio greeting, "say it out loud", "record a message for <someone>", or a message "in the gangster voice" or another voice style.
---

# speakeasy: voice messages

You write what is said, a local voice (Kokoro-82M, offline) speaks it into an MP3, the user listens,
and only then does it go anywhere.

`<plugin>` below is this plugin's folder (`${CLAUDE_PLUGIN_ROOT}`; the folder two levels above this
file). The voice lives in `%LOCALAPPDATA%\speakeasy`.

## 1. Check the voice is set up

`%LOCALAPPDATA%\speakeasy\venv\Scripts\python.exe` and `%LOCALAPPDATA%\speakeasy\models\` must
exist. If not, run `pwsh -NoProfile -File <plugin>/scripts/setup.ps1` (downloads about 350 MB; tell
the user first). It also needs `ffmpeg` on PATH.

## 2. Write the script

- Ask nothing you can settle yourself. Take the recipient, the purpose and the style from the
  request. Default style: `plain`.
- Write for the ear: short sentences, one thought per line. Each line becomes a paragraph with a
  short pause after it. Keep it under about 90 seconds (roughly 200 words) unless asked otherwise.
- Introduce yourself as Claude when the listener may not expect a voice from you.
- Spell numbers, versions and IDs the way they should be said ("two point seven", "eighty-two
  forty-six"). Drop URLs, emails and code; put those in the text message instead.
- **gangster** style: a 1930s movie mobster. "See", "nyeah", "capisce", dropped g's ("lookin'"),
  "the boss", "the joint". Keep it friendly; the joke is the voice, never a threat.
- Save it as a UTF-8 text file in the session's scratchpad (or a temp folder), named after its
  purpose, e.g. `checkin.txt`.

## 3. Speak it

```
%LOCALAPPDATA%\speakeasy\venv\Scripts\python.exe -I <plugin>/scripts/speak.py <text-file> <out.mp3> --style plain|gangster [--voice V] [--speed S]
```

- Voices: `af_heart` (warm, American female; plain), `am_onyx` (deep, American male; gangster),
  `am_michael`, `bf_emma`, `bm_george` (British). `--voice` and `--speed` override the style.
- A word said wrong: run with `--show-phonemes`, find the IPA it uses, and add a line
  `<what it says> <what is wanted>` to `%LOCALAPPDATA%\speakeasy\lexicon.txt`. Only with the
  user's agreement; that file applies to every message.

## 4. The user listens first. Always.

Give the full path of the MP3 and its length, and show the script. Stop there. Nothing is sent, posted
or uploaded until the user says so in chat for this message. A rewrite means a new render and a new
listen.

## 5. Send it in Teams (only on the user's go-ahead)

Use the windows-app-manager plugin's tools (load its `using-windows-app-manager` skill). Teams'
labels follow its language, so find controls by role and position, not only by English names.

1. Find the Teams window (process `ms-teams`). If the session is locked (`SessionLocked`), stop and
   say so; do not retry.
2. Open the recipient's chat from the chat list. Check the window title names that person before
   going on. If there are two people with that name, ask.
3. Click the compose box and type a short line to go with the audio (the same style; links go
   here). Use `type_text` with the unicode method.
4. Attach the MP3: the paperclip button in the compose box, then the menu item to upload from this
   device, then fill the Open dialog with `file_dialog`.
5. Capture the window and check the draft: right chat, text, the MP3 attached. Then press Send and
   capture again to confirm it was sent.

Report what was sent, to whom and when. If the user only wanted the file, stop after step 4.

## Rules

- No sending, posting or uploading without the user's go-ahead for that message.
- The voice is synthetic. Never present it as a real person's voice or imitate a real person.
- Don't put passwords, keys or other secrets in a message.
