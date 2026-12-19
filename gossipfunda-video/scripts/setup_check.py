#!/usr/bin/env python3
"""Gossipfunda Video Skill - step 0: check the free programs this skill needs."""
import importlib, os, platform, shutil, sys

ok = True
def need(name, good, fix):
    global ok
    print(("OK      " if good else "MISSING ") + name + ("" if good else "\n         fix: " + fix))
    ok = ok and good

sysname = platform.system()
need("Python 3.9+", sys.version_info >= (3, 9), "install Python from python.org")
for mod, pkg in (("PIL", "pillow"), ("numpy", "numpy")):
    try: importlib.import_module(mod); good = True
    except ImportError: good = False
    need(pkg, good, f"{sys.executable} -m pip install {pkg}")
ff = {"Windows": "winget install Gyan.FFmpeg   (then open a new terminal)",
      "Darwin": "brew install ffmpeg"}.get(sysname, "sudo apt install ffmpeg")
need("ffmpeg", shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None, ff)
need("ELEVENLABS_API_KEY", bool(os.environ.get("ELEVENLABS_API_KEY")),
     "free key at elevenlabs.io > Profile > API keys, then set ELEVENLABS_API_KEY")
print("\nALL READY" if ok else "\nFix the MISSING lines above, then run this again.")
sys.exit(0 if ok else 1)
