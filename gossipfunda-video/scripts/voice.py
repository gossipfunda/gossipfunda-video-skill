#!/usr/bin/env python3
"""Gossipfunda Video Skill - step 2: make the voice.

Reads storyboard.json, makes one ElevenLabs voice clip per scene, and saves
word timings, so every picture and caption can be timed to every word.

Needs: ELEVENLABS_API_KEY (free account works: elevenlabs.io).
Voice: storyboard "voice_id", or env ELEVENLABS_VOICE_ID, or the first voice
in your ElevenLabs account.

Usage: python3 voice.py work/storyboard.json
Output: work/voice/scene_XX.mp3 and work/voice/timings.json
"""
import base64, json, os, sys, urllib.request, urllib.error
from pathlib import Path

API = "https://api.elevenlabs.io/v1"


def call(method, path, key, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs error {e.code}: {e.read().decode()[:300]}")


def words_from_alignment(al):
    chars = al["characters"]; st = al["character_start_times_seconds"]; en = al["character_end_times_seconds"]
    words, cur, s = [], "", None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur: words.append({"t": cur, "s": s, "e": last})
            cur, s = "", None
        else:
            if s is None: s = a
            cur += c; last = b
    if cur: words.append({"t": cur, "s": s, "e": last})
    return words


def main():
    sb_path = Path(sys.argv[1]); sb = json.loads(sb_path.read_text())
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("No ELEVENLABS_API_KEY. Make a free key at elevenlabs.io > Profile > API keys, then set it:\n"
                 "  Mac/Linux:  export ELEVENLABS_API_KEY=your_key\n  Windows:    setx ELEVENLABS_API_KEY your_key  (then open a new terminal)")
    voice = sb.get("voice_id") or os.environ.get("ELEVENLABS_VOICE_ID")
    if not voice:
        vs = call("GET", "/voices", key).get("voices", [])
        if not vs: sys.exit("No voices in your ElevenLabs account. Add one from the Voice Library.")
        voice = vs[0]["voice_id"]; print("Using voice:", vs[0].get("name"), voice)
    model = sb.get("voice_model", "eleven_multilingual_v2")
    out = sb_path.parent / "voice"; out.mkdir(exist_ok=True)
    timings = []
    for i, sc in enumerate(sb["scenes"]):
        text = sc["say"].strip()
        r = call("POST", f"/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128", key,
                 {"text": text, "model_id": model})
        f = out / f"scene_{i:02d}.mp3"; f.write_bytes(base64.b64decode(r["audio_base64"]))
        al = r.get("alignment") or r.get("normalized_alignment")
        timings.append({"scene": i, "file": f.name, "words": words_from_alignment(al)})
        print(f"scene {i}: {len(text)} chars -> {f.name}")
    (out / "timings.json").write_text(json.dumps(timings, indent=1))
    print("Voice done:", out / "timings.json")


if __name__ == "__main__":
    main()
