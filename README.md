# Gossipfunda Video Skill (free)

Make a full explainer video from **one topic**: script, voice, pictures, music and word-by-word captions.
Works as a skill for **Claude** (Claude Code / the Code tab in the Claude desktop app). Other AI coding tools that read `SKILL.md` skills can use it too.

- Voice first, then every picture is timed to every word (no boring slideshow)
- All pictures drawn in code: no stock images, no copyright problems
- 4 styles: `gossipfunda`, `whiteboard`, `storybook`, `comic`, and you can mix two into **your own** style
- 16:9 for YouTube, 9:16 for Shorts, Reels and TikTok

Full guide with pictures: https://gossipfunda.com/claude-explainer-video/#gossipfunda-video-skill

## Start in 1 minute
1. Open the Claude desktop app, click the **Code** tab, and open an empty folder.
2. Paste this line (change the topic):

```
Install the Gossipfunda Video Skill from https://github.com/gossipfunda/gossipfunda-video-skill into .claude/skills, then make a 60-second video about: why cats knock things off tables
```

3. The first time, it checks for a few free programs (Python packages and ffmpeg). Say **yes**.
4. You need a free ElevenLabs key for the voice (elevenlabs.io > Profile > API keys). Set it in your terminal as `ELEVENLABS_API_KEY`. Never paste keys into a chat.
5. Don't like something? Just say what's off, for example: "make the hook shorter" or "use the comic style".

## Make it your channel's style
Pick two styles you love and say: **"Mix comic and storybook with my colors and make this my channel's skill."**

## Files
| Path | What it does |
|---|---|
| `gossipfunda-video/SKILL.md` | The instructions the AI follows |
| `gossipfunda-video/scripts/setup_check.py` | Checks the free programs |
| `gossipfunda-video/scripts/voice.py` | Makes the voice + word timings (ElevenLabs) |
| `gossipfunda-video/scripts/render.py` | Draws the pictures and builds the MP4 |
| `gossipfunda-video/styles/` | The 4 styles (JSON) |
| `gossipfunda-video/examples/` | A sample storyboard |

## A note on money
YouTube does not pay for mass-produced copies of one template. Use the skill for the look, and bring new ideas every time.

Made with love by [Gossipfunda](https://gossipfunda.com) · YouTube [@gossipfunda](https://www.youtube.com/@gossipfunda) · MIT license
