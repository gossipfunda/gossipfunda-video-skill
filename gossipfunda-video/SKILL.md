---
name: gossipfunda-video
description: Make a short explainer video (script, ElevenLabs voice, pictures drawn in code, music, word-timed captions) from just a topic. Use when the user asks for a video, explainer, reel or short about any topic, or wants to make or remix their own video style. By Gossipfunda (gossipfunda.com).
---

# Gossipfunda Video Skill

Turn one topic into a finished MP4: script, voice, pictures, music and word-by-word captions.
Voice is made FIRST, then every picture and caption is timed to every word (no slideshow feel).
All pictures are drawn in code, so there are no stock images and no copyright worries.

Scripts are in `scripts/` next to this file. Work in a folder called `work/` inside the user's project folder.

## Step 0: check the tools (first time only)
Run `python3 scripts/setup_check.py` (on Windows use `python`).
If something is MISSING, show the user the fix line and ask before installing. Typical fixes:
- `python -m pip install pillow numpy`
- ffmpeg: Windows `winget install Gyan.FFmpeg`, Mac `brew install ffmpeg`, Linux `sudo apt install ffmpeg`
- ElevenLabs key: the user makes a free key at elevenlabs.io (Profile > API keys) and sets `ELEVENLABS_API_KEY`.
  Never ask the user to paste the key into the chat. Ask them to set it in their terminal.

## Step 1: write the storyboard
Write `work/storyboard.json`. Copy the shape of `examples/storyboard_example.json`.
- Length: about 140 spoken words per minute. Default 45 to 60 seconds, 4 to 7 scenes.
- Scene 1 is the HOOK: a surprising fact, a problem, or a question, in under 12 words.
- Short sentences. Common words. One idea per scene.
- Each scene has `say` (what the voice says), `headline` (max 6 words) and `visual`:
  - `{"type":"title","text":"?!"}` big burst shape with short text
  - `{"type":"list","items":[...]}` or `"steps"` (numbered). Start each item with a word that is also SAID in `say`, so it pops in exactly when that word is spoken.
  - `{"type":"number","value":15,"prefix":"","suffix":" hrs","label":"..."}` counting number
  - `{"type":"compare","labels":["Before","After"],"items":["...","..."]}`
  - `{"type":"quote","text":"..."}`
- Pick `"format"`: `"16:9"` for YouTube, `"9:16"` for Shorts, Reels and TikTok.
- Pick `"style"`: `"gossipfunda"`, `"whiteboard"`, `"storybook"` or `"comic"` (files in `styles/`).
- Optional: `"voice_id"` (an ElevenLabs voice ID), `"music"`: `"calm"`, `"warm"`, `"bouncy"` or `null` for none, `"brand"`: small text in the corner.
Show the user the script (the `say` lines) and get an OK before making the voice, because voice uses their ElevenLabs credits.

## Step 2: make the voice
`python3 scripts/voice.py work/storyboard.json`
This saves one clip per scene and word timings in `work/voice/`.

## Step 3: check one picture, then build the video
- `python3 scripts/render.py work/storyboard.json --still 1` makes `work/still_01.png`. Look at it. Fix text that is too long.
- `python3 scripts/render.py work/storyboard.json --preview` is a fast small test.
- `python3 scripts/render.py work/storyboard.json` makes the full video in `work/`.
Tell the user where the MP4 is.

## Step 4: fix what the user says is off
Change only what they ask: a line of `say` (then run voice.py again), a headline, a visual, the style or the format.
Then build again.

## Make your channel's own style (remix)
A copy of one style looks like everyone else. A mix of two is yours.
1. `"style": ["comic", "storybook"]` takes colors from the first and shapes and fonts from the second.
2. To save it: copy a file in `styles/`, rename it (for example `styles/my-channel.json`), change the colors
   (`bg`, `ink`, `accent`, `accent2`, `caption_hi`) to the user's brand colors, and set `"style": "my-channel"`.
When the user says "make this my channel's skill", do exactly that and use their style by default from then on.

## Rules
- Facts must be true. If you are not sure of a number, leave it out.
- Never use real people's voices, logos or faces.
- YouTube does not pay for mass-produced copies. Every video needs a new idea, not just new words.

Made by Gossipfunda. More free guides: https://gossipfunda.com
