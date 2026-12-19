#!/usr/bin/env python3
"""Gossipfunda Video Skill - step 3: draw every picture in code and build the video.

Usage:
  python3 render.py work/storyboard.json                # full video
  python3 render.py work/storyboard.json --preview      # fast small check
  python3 render.py work/storyboard.json --still 3      # one PNG of scene 3

Needs: Python 3.9+, Pillow, numpy, ffmpeg. Voice from voice.py first.
Made by Gossipfunda (gossipfunda.com). Free to use. MIT licence.
"""
import argparse, json, math, os, random, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
STYLES = HERE.parent / "styles"
FPS = 30
SR = 44100
GAP = 0.25  # seconds of air between scenes

# ---------------- fonts (works on Windows, Mac, Linux) ----------------
FONT_CANDIDATES = {
    "black": ["C:/Windows/Fonts/ariblk.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf",
              "/usr/share/fonts/opentype/inter/Inter-Black.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "bold": ["C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
             "/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "serif": ["C:/Windows/Fonts/georgiab.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"],
}
_fc = {}
def F(kind, size):
    k = (kind, size)
    if k not in _fc:
        for p in FONT_CANDIDATES.get(kind, []) + FONT_CANDIDATES["bold"]:
            if os.path.exists(p):
                _fc[k] = ImageFont.truetype(p, size); break
        else:
            _fc[k] = ImageFont.load_default(size)
    return _fc[k]

def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ---------------- styles ----------------
def load_style(spec):
    """spec: a style name, a path to a .json, or a list of two (a remix)."""
    if isinstance(spec, list):
        a, b = load_style(spec[0]), load_style(spec[1])
        mix = dict(b); mix.update({k: a[k] for k in ("bg", "accent", "accent2", "caption_hi")})
        mix["name"] = f"{a['name']}+{b['name']}"; return mix
    if isinstance(spec, dict): return spec
    p = Path(spec)
    if not p.exists(): p = STYLES / f"{spec}.json"
    if not p.exists(): sys.exit(f"Style not found: {spec}. Pick one in {STYLES}")
    return json.loads(p.read_text())

# ---------------- audio ----------------
def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True).stdout.strip())

def music_bed(mood, seconds):
    """A soft music loop made in code (no samples, no copyright)."""
    t = np.arange(int(seconds * SR)) / SR
    roots = {"calm": [220, 196, 175, 196], "warm": [196, 165, 175, 147], "bouncy": [262, 220, 175, 196]}[mood if mood in ("calm", "warm", "bouncy") else "calm"]
    bar = 2.0 if mood == "bouncy" else 3.0
    out = np.zeros_like(t)
    for i, r in enumerate(roots * int(seconds / (bar * len(roots)) + 2)):
        a, b = int(i * bar * SR), int((i + 1) * bar * SR)
        if a >= len(t): break
        seg = t[a:b] - t[a]
        env = np.minimum(1, seg / 0.4) * np.minimum(1, (bar - seg) / 0.6)
        chord = sum(np.sin(2 * np.pi * f * seg) for f in (r, r * 1.25, r * 1.5)) / 3
        if mood == "bouncy":
            chord += 0.5 * np.sin(2 * np.pi * r * 2 * seg) * (np.sin(2 * np.pi * 4 / bar * seg) > 0)
        out[a:b] += chord[:len(out[a:b])] * env[:len(out[a:b])]
    return (out / (np.abs(out).max() + 1e-9) * 0.07).astype(np.float32)

def build_audio(work, timings, music):
    clips, starts, t = [], [], 0.4
    for tm in timings:
        f = work / "voice" / tm["file"]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
        a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        fi, fo = int(0.01 * SR), int(0.05 * SR)
        a = a.copy(); a[:fi] *= np.linspace(0, 1, fi); a[-fo:] *= np.linspace(1, 0, fo)  # no clicks at cuts
        clips.append(a); starts.append(t); t += len(a) / SR + GAP
    total = t + 0.6
    mix = np.zeros(int(total * SR) + 1, np.float32)
    for a, s in zip(clips, starts):
        i = int(s * SR); mix[i:i + len(a)] += a
    if music:
        mb = music_bed(music, total + 1)[:len(mix)]; mix[:len(mb)] += mb
    mix = np.clip(mix / (np.abs(mix).max() + 1e-9) * 0.9, -1, 1)
    p = work / "audio_mix.wav"
    with wave.open(str(p), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return p, starts, [len(a) / SR for a in clips], total

# ---------------- drawing ----------------
def wrap(d, text, font, maxw):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: line = t
        else: out.append(line); line = w
    if line: out.append(line)
    return out

def background(st, W, H, seed):
    a, b = rgb(st["bg"][0]), rgb(st["bg"][1])
    g = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(a) * (1 - g) + np.array(b) * g).repeat(W, 1).astype(np.uint8)
    im = Image.fromarray(arr, "RGB"); d = ImageDraw.Draw(im, "RGBA")
    rnd = random.Random(seed); ac = rgb(st["accent"]); ac2 = rgb(st["accent2"])
    for _ in range(7):  # soft shapes drawn in code
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(min(W, H) // 12, min(W, H) // 5)
        c = ac if rnd.random() < 0.5 else ac2
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (28,))
    if st.get("name", "").startswith("comic") or "comic" in st.get("name", ""):
        for x in range(0, W, 28):
            for y in range(0, H, 28):
                d.ellipse((x, y, x + 5, y + 5), fill=(0, 0, 0, 18))
    if st.get("grain"):
        n = np.random.default_rng(seed).integers(-st["grain"], st["grain"], (H, W, 1))
        im = Image.fromarray(np.clip(np.array(im).astype(int) + n, 0, 255).astype(np.uint8))
    return im

def card(d, box, st):
    d.rounded_rectangle(box, st["corner"], fill=rgb(st["card"]), outline=rgb(st["card_line"]), width=st["line_width"])

def pop(t, t0, d=0.25):
    """0..1 grow-in with a small overshoot."""
    x = max(0.0, min(1.0, (t - t0) / d))
    return 0 if x <= 0 else min(1.08, 1 - (1 - x) ** 3 + 0.08 * math.sin(math.pi * x))

def reveal_times(items, words, scene_len):
    """time each item appears: when its first word is spoken, else evenly."""
    ts, wi = [], 0
    for k, it in enumerate(items):
        first = it.split()[0].lower().strip(".,!?:;") if it.split() else ""
        hit = None
        for j in range(wi, len(words)):
            if words[j]["t"].lower().strip(".,!?:;\"'") == first: hit = j; break
        if hit is not None: ts.append(words[hit]["s"]); wi = hit + 1
        else: ts.append(scene_len * (k + 0.5) / (len(items) + 0.5))
    return ts

def draw_scene(base, sc, st, W, H, t, words, slen):
    im = base.copy(); d = ImageDraw.Draw(im, "RGBA")
    ink, ac, ac2 = rgb(st["ink"]), rgb(st["accent"]), rgb(st["accent2"])
    vert = H > W; u = min(W, H) / 1080
    hf = F(st["font_head"], int((86 if not vert else 92) * u)); bf = F(st["font_body"], int(52 * u))
    top = int(H * (0.12 if vert else 0.08))
    v = sc.get("visual", {"type": "title"}); typ = v.get("type", "title")
    head = sc.get("headline", "")
    if head:
        s = pop(t, 0.0)
        lines = wrap(d, head, hf, W * 0.86)
        for i, ln in enumerate(lines):
            y = top + i * hf.size * 1.15 + (1 - s) * 30
            d.text((W / 2, y), ln, font=hf, fill=ink if s > 0 else (0, 0, 0, 0), anchor="mt",
                   stroke_width=int(3 * u) if st["name"].startswith("comic") else 0, stroke_fill=(255, 255, 255))
        top += int(len(lines) * hf.size * 1.15 + 40 * u)
    items = v.get("items", [])
    bottom = int(H * (0.72 if vert else 0.80))
    if typ in ("list", "steps") and items:
        ts = reveal_times(items, words, slen)
        n = len(items); gap = int(22 * u)
        bh = min(int(130 * u), (bottom - top - gap * (n - 1)) // n)
        for k, (it, t0) in enumerate(zip(items, ts)):
            s = pop(t, t0)
            if s <= 0: continue
            y = top + k * (bh + gap); x0 = int(W * 0.08); x1 = int(W * 0.92)
            off = (1 - min(1, s)) * 80 * u
            card(d, (x0 + off, y, x1 + off, y + bh), st)
            tag = str(k + 1) if typ == "steps" else "+"
            d.ellipse((x0 + 18 * u + off, y + bh / 2 - 34 * u, x0 + 86 * u + off, y + bh / 2 + 34 * u), fill=ac)
            d.text((x0 + 52 * u + off, y + bh / 2), tag, font=F("black", int(44 * u)), fill=(255, 255, 255), anchor="mm")
            f2 = bf
            while d.textlength(it, font=f2) > (x1 - x0 - 140 * u) and f2.size > 26: f2 = F(st["font_body"], f2.size - 4)
            d.text((x0 + 110 * u + off, y + bh / 2), it, font=f2, fill=ink, anchor="lm")
    elif typ == "number":
        val = float(v.get("value", 100)); s = min(1, t / max(0.5, slen * 0.6))
        num = val * (1 - (1 - s) ** 3)
        txt = v.get("prefix", "") + (f"{num:,.0f}" if val >= 10 else f"{num:.1f}") + v.get("suffix", "")
        nf = F("black", int(230 * u))
        cy = (top + bottom) / 2 - 40 * u
        d.text((W / 2, cy), txt, font=nf, fill=ac, anchor="mm", stroke_width=int(8 * u), stroke_fill=ink)
        if v.get("label"): d.text((W / 2, cy + 160 * u), v["label"], font=bf, fill=ink, anchor="mm")
    elif typ == "compare" and len(items) >= 2:
        ts = reveal_times(items[:2], words, slen)
        cols = [(0.06, 0.48), (0.52, 0.94)] if not vert else [(0.08, 0.92), (0.08, 0.92)]
        for k in range(2):
            s = pop(t, ts[k])
            if s <= 0: continue
            if vert:
                h2 = (bottom - top - 30 * u) / 2; box = (W * 0.08, top + k * (h2 + 30 * u), W * 0.92, top + k * (h2 + 30 * u) + h2)
            else:
                box = (W * cols[k][0], top, W * cols[k][1], bottom)
            card(d, box, st)
            col = ac if k == 0 else ac2
            d.rounded_rectangle((box[0], box[1], box[2], box[1] + 70 * u), st["corner"], fill=col)
            d.text(((box[0] + box[2]) / 2, box[1] + 35 * u), (v.get("labels") or ["A", "B"])[k], font=F("black", int(40 * u)), fill=(255, 255, 255), anchor="mm")
            for i, ln in enumerate(wrap(d, items[k], bf, box[2] - box[0] - 60 * u)[:5]):
                d.text(((box[0] + box[2]) / 2, box[1] + 120 * u + i * bf.size * 1.25), ln, font=bf, fill=ink, anchor="mt")
    elif typ == "quote":
        s = pop(t, 0.2)
        if s > 0:
            box = (W * 0.08, top, W * 0.92, bottom); card(d, box, st)
            qf = F(st["font_head"], int(60 * u))
            ls = wrap(d, v.get("text", ""), qf, box[2] - box[0] - 100 * u)
            y0 = (box[1] + box[3]) / 2 - len(ls) * qf.size * 0.6
            for i, ln in enumerate(ls): d.text((W / 2, y0 + i * qf.size * 1.2), ln, font=qf, fill=ink, anchor="mt")
    else:  # title: big shape burst behind the headline
        r = (min(W, H) * 0.18) * pop(t, 0.1, 0.4)
        cx, cy = W / 2, (top + bottom) / 2 + 40 * u
        for k in range(12):
            a = k * math.pi / 6 + t * 0.4
            d.line((cx, cy, cx + math.cos(a) * r * 1.8, cy + math.sin(a) * r * 1.8), fill=ac2 + (120,), width=int(10 * u))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ac, outline=ink, width=st["line_width"])
        if v.get("text"): d.text((cx, cy), v["text"], font=F("black", int(min(r * 0.6, 120 * u)) or 10), fill=ink, anchor="mm")
    return im

def captions(im, st, words, t, W, H):
    if not words: return
    d = ImageDraw.Draw(im); u = min(W, H) / 1080
    cur = 0
    for i, w in enumerate(words):
        if t >= w["s"] - 0.05: cur = i
    g0 = (cur // 3) * 3; grp = words[g0:g0 + 3]
    cf = F("black", int(80 * u))
    tw = sum(d.textlength(w["t"] + " ", font=cf) for w in grp)
    x = (W - tw) / 2; y = H * (0.80 if H > W else 0.93)
    for i, w in enumerate(grp):
        col = rgb(st["caption_hi"]) if g0 + i == cur else rgb(st["caption_fill"])
        d.text((x, y), w["t"], font=cf, fill=col, anchor="ls", stroke_width=int(8 * u), stroke_fill=rgb(st["caption_stroke"]))
        x += d.textlength(w["t"] + " ", font=cf)

def brand(im, text, st, W, H):
    if not text: return
    d = ImageDraw.Draw(im, "RGBA"); u = min(W, H) / 1080
    d.text((W - 30 * u, 30 * u), text, font=F("bold", int(30 * u)), fill=rgb(st["ink"]) + (150,), anchor="ra")

# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard"); ap.add_argument("--out"); ap.add_argument("--preview", action="store_true")
    ap.add_argument("--still", type=int); ap.add_argument("--format")
    a = ap.parse_args()
    sbp = Path(a.storyboard); work = sbp.parent; sb = json.loads(sbp.read_text())
    fmt = a.format or sb.get("format", "16:9")
    W, H = (1920, 1080) if fmt == "16:9" else (1080, 1920)
    if a.preview: W, H = W // 3, H // 3
    st = load_style(sb.get("style", "gossipfunda"))
    tp = work / "voice" / "timings.json"
    if not tp.exists(): sys.exit("No voice yet. Run voice.py first.")
    timings = json.loads(tp.read_text())
    scenes = sb["scenes"]
    bases = [background(st, W, H, i) for i in range(len(scenes))]
    if a.still is not None:
        i = a.still; ln = dur(work / "voice" / timings[i]["file"])
        im = draw_scene(bases[i], scenes[i], st, W, H, ln * 0.8, timings[i]["words"], ln)
        captions(im, st, timings[i]["words"], ln * 0.5, W, H); brand(im, sb.get("brand"), st, W, H)
        out = work / f"still_{i:02d}.png"; im.save(out); print(out); return
    audio, starts, lens, total = build_audio(work, timings, sb.get("music", st.get("music")))
    out = Path(a.out) if a.out else work / ((sb.get("slug") or "video") + ("_preview" if a.preview else "") + ".mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast" if a.preview else "medium",
                           "-crf", "28" if a.preview else "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)],
                          stdin=subprocess.PIPE)
    nfr = int(total * FPS)
    for f in range(nfr):
        t = f / FPS
        i = max([k for k, s in enumerate(starts) if s - 0.12 <= t] or [0])
        lt = t - starts[i]
        im = draw_scene(bases[i], scenes[i], st, W, H, lt, timings[i]["words"], lens[i])
        if -0.05 <= lt <= lens[i] + 0.1: captions(im, st, timings[i]["words"], lt, W, H)
        brand(im, sb.get("brand"), st, W, H)
        ff.stdin.write(im.tobytes())
        if f % (FPS * 10) == 0: print(f"  {int(100 * f / nfr)}%", flush=True)
    ff.stdin.close(); ff.wait()
    print("VIDEO READY:", out, f"({total:.1f} s)")


if __name__ == "__main__":
    main()
