#!/usr/bin/env python3
"""fixtures.py — synthetic reels with KNOWN ground truth, used to validate every analysis tool.

    python3 tools/fixtures.py OUTDIR      # writes easing.mp4, edit.mp4 and truth.json

easing.mp4  540x960@30. Textured elements animated with known eases (power3.out slide, expo.out slide,
            back.out(1.7) scale, sine.inOut fade). The analysers must recover these.
edit.mp4    eight 2.5 s shots joined by a hard cut, dissolve, wipe, flash-to-white, slide, circle-open, zoom.
            A 120 bpm click track runs underneath; the hard cut sits on a beat.
Ground truth lives in truth.json. Nothing here is committed: fixtures are rebuilt in seconds.
"""
import json, os, subprocess, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import easing

W, H, FPS = 540, 960, 30
LIB = easing.library()


def ease(name, t):
    t = float(np.clip(t, 0, 1))
    return float(np.asarray(LIB[name](np.asarray(t))))


def texture(size, seed):
    """Smooth multi-frequency pattern with strong edges: good for template matching, like real UI/illustration."""
    rng = np.random.RandomState(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    img = np.zeros((size, size, 3), np.float32)
    for c in range(3):
        for _ in range(4):
            fx, fy, ph = rng.uniform(0.02, 0.12), rng.uniform(0.02, 0.12), rng.uniform(0, 6.28)
            img[..., c] += np.sin(xx * fx + yy * fy + ph) * 0.5
    img = (img - img.min()) / (img.max() - img.min())
    img = (img * 200 + 30).astype(np.uint8)
    cv2.rectangle(img, (6, 6), (size - 7, size - 7), (245, 245, 245), 3)
    cv2.putText(img, "M", (size // 4, int(size * 0.72)), cv2.FONT_HERSHEY_DUPLEX, size / 55, (255, 255, 255), 3, cv2.LINE_AA)
    return img


def bg():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    b = np.zeros((H, W, 3), np.float32)
    b[..., 0] = 44 + 20 * y[..., 0]; b[..., 1] = 30 + 10 * y[..., 0]; b[..., 2] = 26
    return b.astype(np.uint8)


def paste(canvas, tex, cx, cy, scale=1.0, alpha=1.0):
    h, w = tex.shape[:2]
    M = np.array([[scale, 0, cx - w * scale / 2], [0, scale, cy - h * scale / 2]], np.float32)
    layer = cv2.warpAffine(tex, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (W, H), flags=cv2.INTER_LINEAR)[..., None].astype(np.float32) / 255 * alpha
    canvas[:] = (canvas * (1 - mask) + layer * mask).astype(np.uint8)


def encode(frames_iter, path, crf=16, audio=None, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-f", "lavfi", "-i", audio, "-shortest", "-c:a", "aac", "-b:a", "128k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames_iter:
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()


# ───────────────────────────── easing.mp4 ─────────────────────────────
def make_easing(path):
    texA, texB, texD = texture(160, 1), texture(120, 2), texture(150, 3)
    base = bg(); pill_col = (60, 200, 255)
    truth = {
        "A": {"what": "x slide 100->400 (centre), y fixed", "ease": "power3.out", "t": [0.30, 1.10], "bbox_rest_px": [400 - 80, 100 - 80, 160, 160]},
        "B": {"what": "scale 0->1.0 about centre (hidden before)", "ease": "back.out(1.7)", "t": [1.30, 1.90], "bbox_rest_px": [270 - 60, 450 - 60, 120, 120]},
        "C": {"what": "opacity 0->1", "ease": "sine.inOut", "t": [2.30, 3.10], "bbox_px": [90, 740, 360, 100]},
        "D": {"what": "x slide 420->120 (centre), y fixed", "ease": "expo.out", "t": [2.00, 2.80], "bbox_rest_px": [120 - 75, 260 - 75, 150, 150]},
    }
    n = int(4.2 * FPS)
    def frames():
        for i in range(n):
            t = i / FPS; f = base.copy()
            pa = ease("power3.out", (t - 0.30) / 0.80); paste(f, texA, 100 + 300 * pa, 100)
            if t >= 1.30:
                paste(f, texB, 270, 450, scale=max(ease("back.out(1.7)", (t - 1.30) / 0.60), 0.01))
            pd = ease("expo.out", (t - 2.00) / 0.80) if t >= 2.0 else 0.0
            paste(f, texD, 420 - 300 * pd, 260)
            pc = ease("sine.inOut", (t - 2.30) / 0.80)
            pill = np.full((100, 360, 3), pill_col, np.uint8)
            cv2.putText(pill, "FADE IN", (24, 68), cv2.FONT_HERSHEY_DUPLEX, 1.8, (20, 20, 20), 3, cv2.LINE_AA)
            paste(f, pill, 270, 790, alpha=pc)
            yield f
    encode(frames(), path, crf=18)
    return truth


# ───────────────────────────── edit.mp4 ─────────────────────────────
SHOT_COLORS = [(70, 40, 20), (60, 200, 250), (160, 40, 190), (130, 130, 20), (40, 120, 240), (150, 60, 90), (30, 30, 30), (200, 120, 30)]


def make_shot(path, k, dur=2.5):
    col = SHOT_COLORS[k]; tex = texture(200, 10 + k)
    base = np.zeros((H, W, 3), np.uint8); base[:] = col
    cv2.rectangle(base, (0, 0), (W, 120), tuple(int(c * 0.6) for c in col), -1)
    cv2.putText(base, f"SHOT {k + 1}", (30, 85), cv2.FONT_HERSHEY_DUPLEX, 2.2, (255, 255, 255), 4, cv2.LINE_AA)
    n = int(dur * FPS)
    def frames():
        for i in range(n):
            t = i / FPS; f = base.copy()
            p = ease("power2.out", min(t / 1.2, 1))
            paste(f, tex, 70 + 400 * p if k % 2 == 0 else 470 - 400 * p, 400 + 60 * k)
            paste(f, tex, 270, 760, scale=0.5 + 0.5 * ease("power3.out", min(t / 0.9, 1)))
            yield f
    encode(frames(), path, crf=10)


def make_edit(path, workdir):
    os.makedirs(workdir, exist_ok=True)
    clips = []
    for k in range(8):
        p = os.path.join(workdir, f"shot{k}.mp4"); make_shot(p, k); clips.append(p)
    trans = [None, ("cut", 0.0), ("fade", 0.5), ("wipeleft", 0.5), ("fadewhite", 0.4), ("slideleft", 0.5), ("circleopen", 0.5), ("zoomin", 0.6)]
    d = 2.5; length = d; steps = []; truth = []
    ins = sum([["-i", c] for c in clips], [])
    norm = "settb=1/30,setpts=PTS-STARTPTS,fps=30,format=yuv420p"
    fc = [f"[{k}:v]{norm}[n{k}]" for k in range(8)]; last = "[n0]"
    for k in range(1, 8):
        name, td = trans[k]
        if name == "cut":
            fc.append(f"{last}[n{k}]concat=n=2:v=1:a=0,{norm}[v{k}]"); cut_at = length; length += d
            truth.append({"kind": "hard_cut", "t": round(cut_at, 3), "duration": 0.0})
        else:
            off = length - td
            fc.append(f"{last}[n{k}]xfade=transition={name}:duration={td}:offset={off:.3f},{norm}[v{k}]"); length = length + d - td
            truth.append({"kind": name, "t": round(off, 3), "duration": td})
        last = f"[v{k}]"
    silent = os.path.join(workdir, "edit_silent.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", last, "-r", str(FPS),
                        "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", silent], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    expr = "0.55*sin(2*PI*880*t)*exp(-28*mod(t,0.5))+0.5*sin(2*PI*110*t)*exp(-14*mod(t,2.0))"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={length:.3f}",
                        "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", path], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    return {"bpm": 120, "duration": round(length, 3), "shots": 8, "transitions": truth, "hard_cut_on_beat": True}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/mr-fixtures"
    os.makedirs(out, exist_ok=True)
    truth = {"easing": make_easing(os.path.join(out, "easing.mp4")), "edit": make_edit(os.path.join(out, "edit.mp4"), os.path.join(out, "_parts"))}
    with open(os.path.join(out, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    print("wrote", out, "-> easing.mp4 edit.mp4 truth.json")


if __name__ == "__main__":
    main()
