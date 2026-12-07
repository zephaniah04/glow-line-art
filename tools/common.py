"""common.py — shared helpers for the Motion Reel analysis toolkit.

Frames are read through an ffmpeg pipe (frame-accurate, no seek drift) instead of cv2 random seeks.
Everything here is deterministic: same input file + same arguments -> same numbers.
"""
import json, os, shutil, subprocess, sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_fb = os.environ.get("FFMPEG_DIR", "")
if not shutil.which("ffmpeg") and _fb and os.path.isdir(_fb):
    os.environ["PATH"] += os.pathsep + _fb


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def need(tool):
    if not shutil.which(tool):
        sys.exit(f"{tool} not found on PATH (set FFMPEG_DIR, or run tools/doctor.py)")


def probe(path):
    """Container + first video/audio stream facts. fps is the average rate (variable-rate reels are common)."""
    need("ffprobe")
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "format=duration,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,channels,sample_rate:stream_tags=rotate",
             "-of", "json", path])
    if r.returncode:
        sys.exit(f"ffprobe failed on {path}:\n{r.stderr[-800:]}")
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)

    def rate(s):
        for k in ("avg_frame_rate", "r_frame_rate"):
            n, _, d = (s.get(k) or "0/0").partition("/")
            if float(d or 0):
                return round(float(n) / float(d), 3)
        return None

    return {"duration": float(j["format"].get("duration") or 0), "bit_rate": int(j["format"].get("bit_rate") or 0),
            "width": v and v["width"], "height": v and v["height"], "fps": v and rate(v),
            "frames": v and int(v["nb_frames"]) if v and v.get("nb_frames", "").isdigit() else None,
            "codec": v and v.get("codec_name"), "has_audio": a is not None, "channels": a and a.get("channels")}


def read_frames(path, start=0.0, end=None, fps=None, width=None, gray=False, vf_extra=""):
    """Decode [start, end) to a numpy array (n, h, w[, 3]) in BGR (cv2 order). fps=None keeps every native frame.
    Returns (frames, times) where times[i] is the presentation time of frame i in seconds."""
    need("ffmpeg")
    info = probe(path)
    W, H = info["width"], info["height"]
    if width:
        W2, H2 = width // 2 * 2, int(round(H * width / W / 2)) * 2
    else:
        W2, H2 = W, H
    chain = []
    if fps:
        chain.append(f"fps={fps}")
    if width:
        chain.append(f"scale={W2}:{H2}:flags=area")
    if vf_extra:
        chain.append(vf_extra)
    chain.append("format=gray" if gray else "format=bgr24")
    cmd = ["ffmpeg", "-v", "error"]
    if start:
        cmd += ["-ss", f"{start:.4f}"]
    cmd += ["-i", path]
    if end is not None:
        cmd += ["-t", f"{max(end - start, 0.001):.4f}"]
    cmd += ["-an", "-vf", ",".join(chain), "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    px = H2 * W2 * (1 if gray else 3)
    arr = np.frombuffer(raw, np.uint8)
    n = len(arr) // px
    arr = arr[: n * px].reshape((n, H2, W2) if gray else (n, H2, W2, 3))
    step = 1.0 / (fps or info["fps"] or 30)
    return arr, [start + i * step for i in range(n)]


def tc(t, frames_fps=None):
    """00:03.52 (and optionally +frame index)."""
    m, s = divmod(max(t, 0), 60)
    out = f"{int(m):02d}:{s:05.2f}"
    return out + (f" f{int(round(t * frames_fps))}" if frames_fps else "")


def font(size):
    from PIL import ImageFont
    for f in ("DejaVuSans.ttf", "arial.ttf", "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def tile_label(img_bgr, text, pos="top", size=13):
    """Burn a readable label into a BGR frame (outlined text)."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(img_bgr[..., ::-1]); d = ImageDraw.Draw(im); f = font(size)
    x, y = 4, 3 if pos == "top" else im.height - size - 7
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((x + dx, y + dy), text, fill=(0, 0, 0), font=f)
    d.text((x, y), text, fill=(255, 255, 255), font=f)
    return np.asarray(im)[..., ::-1].copy()


def save_png(img_bgr, path):
    import cv2
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    cv2.imwrite(path, img_bgr)
    return path


def load_json(path, default=None):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def dump_json(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


def project_dir(pid):
    return os.path.join(ROOT, "projects", pid)
