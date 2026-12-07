#!/usr/bin/env python3
"""doctor.py — is this machine ready? Prints what is missing and the one command that fixes it.

    python3 tools/doctor.py            # local checks only (fast, offline)
    python3 tools/doctor.py --online   # also asks npm whether HyperFrames and REA are reachable
"""
import importlib, os, shutil, subprocess, sys

OK, BAD, WARN = "ok  ", "MISS", "warn"
rows = []


def row(state, name, detail="", fix=""):
    rows.append((state, name, detail, fix))


def sh(*cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return f"error: {e}"


def main():
    online = "--online" in sys.argv
    py = sys.version_info
    row(OK if py >= (3, 10) else BAD, "python >= 3.10", f"{py.major}.{py.minor}.{py.micro}", "install Python 3.10+")
    for tool in ("ffmpeg", "ffprobe"):
        p = shutil.which(tool)
        row(OK if p else BAD, tool, (sh(tool, "-version").splitlines() or [""])[0][:60] if p else "not on PATH", "apt install ffmpeg | brew install ffmpeg (or set FFMPEG_DIR)")
    for mod, pipname in (("numpy", "numpy"), ("cv2", "opencv-python-headless"), ("PIL", "pillow"), ("scipy", "scipy"), ("librosa", "librosa"),
                         ("scenedetect", "scenedetect"), ("yt_dlp", "yt-dlp")):
        try:
            m = importlib.import_module(mod)
            row(OK, f"py:{mod}", getattr(m, "__version__", ""))
        except Exception as e:
            row(BAD, f"py:{mod}", type(e).__name__, f"pip install {pipname}   (or: bash setup.sh)")
    node = shutil.which("node")
    row(OK if node else WARN, "node (for HyperFrames / REA)", sh("node", "--version") if node else "not found", "install Node 22+ (needed to render with HyperFrames and to run REA)")
    row(OK if shutil.which("npx") else WARN, "npx", "", "comes with Node")
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser") or os.environ.get("CHROME_PATH")
    pw = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    pwc = None
    if pw and os.path.isdir(pw):
        pwc = next((os.path.join(pw, d) for d in sorted(os.listdir(pw)) if d.startswith("chromium")), None)
    row(OK if (chrome or pwc) else WARN, "chrome/chromium (HyperFrames render, web-motion capture)", chrome or pwc or "not found", "install Chrome or Chromium (or set CHROME_PATH)")
    if online and shutil.which("npm"):
        for pkg in ("hyperframes", "rea-agents"):
            out = sh("npm", "view", pkg, "version", timeout=60).splitlines()
            ver = out[-1] if out else ""
            row(OK if ver and ver[0].isdigit() else WARN, f"npm:{pkg}", ver or "unreachable", "check network / registry access")
    w = max(len(r[1]) for r in rows)
    bad = 0
    for state, name, detail, fix in rows:
        print(f"[{state}] {name:<{w}}  {detail}" + (f"   -> {fix}" if state != OK and fix else ""))
        bad += state == BAD
    print("\n" + ("READY for analysis (depth 0-4)." if not bad else f"{bad} required item(s) missing."))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
