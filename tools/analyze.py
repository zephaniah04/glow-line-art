#!/usr/bin/env python3
"""analyze.py — depth 0-3 teardown of a reference video (local file or URL).

    python3 tools/analyze.py <file-or-url> --out projects/<id>/analysis [--cut-threshold 22] [--no-audio]

Writes into --out:
    report.json            every measurement (the machine-readable truth)
    sheets/*.png           contact sheets: 1fps overview (paginated), per-shot first/mid/last, rhythm chart
    _media/source.*        the input (downloaded with yt-dlp for URLs). Gitignored.
    _media/proxy.mp4       cropped analysis copy when the picture is a strip inside a screen recording. Gitignored.
    _media/audio.wav       loudness-normalised mono audio. Gitignored.

What is measured (and how far to trust it):
    video       size / fps / duration; crop for screen recordings (phone UI bars, letterbox)
    shots       hard cuts (PySceneDetect ContentDetector; ffmpeg scdet fallback). Soft transitions need transitions.py
    shot look   brightness, contrast, dark ratio, colourfulness, 4 dominant colours (k-means) per shot
    shot motion global motion per shot from optical flow: push_in/pull_out/move_*/roll + pace. This is *camera or
                whole-layer* motion; it says nothing about individual elements (that is motion_trace.py)
    audio       tempo, beats, peak candidates (where music builds then hits), cut-to-beat alignment
    flashes     white flash / impact frames
    energy      per-frame motion energy (the "rhythm chart")

Lineage: the shot_details / audio / peak_candidates logic descends from ReelMimic's analyze.py (MIT,
references/reelmimic/skills/video-clone/scripts/analyze.py); sheets, cut-to-beat alignment, energy chart and
the ledger are new.
"""
import argparse, collections, hashlib, os, re, shutil, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (ROOT, run, probe, read_frames, tc, tile_label, save_png, dump_json, load_json, font)
import transitions as transitions_mod

CACHE = os.path.join(os.path.expanduser("~"), ".motionreel", "cache")
ANALYZE_VERSION = 3


# ───────────────────────────── intake ─────────────────────────────
def fetch(src, media):
    os.makedirs(media, exist_ok=True)
    if os.path.isfile(src):
        dst = os.path.join(media, "source" + os.path.splitext(src)[1].lower())
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copyfile(src, dst)
        return dst
    tmpl = os.path.join(media, "source.%(ext)s")
    r = run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1920]+ba/b[height<=1920]/b", "--merge-output-format", "mp4",
             "-o", tmpl, "--no-playlist", src])
    if r.returncode:
        sys.exit("download failed (yt-dlp):\n" + r.stderr[-1500:] + "\nTip: download the file yourself and pass the path.")
    for f in os.listdir(media):
        if f.startswith("source."):
            return os.path.join(media, f)
    sys.exit("download produced no file")


def detect_crop(path, dur, w, h):
    """Most common cropdetect box; None when the picture already fills the frame."""
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-t", str(min(dur, 60)), "-vf", "fps=2,cropdetect=limit=24:round=2:reset=1", "-f", "null", "-"])
    boxes = collections.Counter(re.findall(r"crop=(\d+:\d+:\d+:\d+)", r.stderr))
    if not boxes:
        return None
    cw, ch, cx, cy = map(int, boxes.most_common(1)[0][0].split(":"))
    if cw * ch > .85 * w * h:
        return None
    return {"w": cw, "h": ch, "x": cx, "y": cy, "note": "picture is a strip inside a larger frame (letterbox / screen recording)"}


def ui_strip_crop(path, dur, w, h):
    """Phone screen recordings sandwich the video between busy UI bands cropdetect cannot see through. Find the band of
    rows whose content changes most over time: that is the playing video."""
    import cv2
    cap = cv2.VideoCapture(path); frames = []
    for k in range(12):
        cap.set(cv2.CAP_PROP_POS_MSEC, (k + .5) / 12 * dur * 1000)
        ok, f = cap.read()
        if ok:
            frames.append(cv2.cvtColor(cv2.resize(f, (w // 4, h // 4)), cv2.COLOR_BGR2GRAY).astype("float32"))
    cap.release()
    if len(frames) < 4:
        return None
    var = np.stack(frames).std(axis=0).mean(axis=1)
    rows = np.where(var > max(6.0, var.max() * .35))[0]
    if not len(rows):
        return None
    runs, start = [], rows[0]
    for a, b in zip(rows, rows[1:]):
        if b != a + 1:
            runs.append((start, a)); start = b
    runs.append((start, rows[-1]))
    y0, y1 = max(runs, key=lambda r: r[1] - r[0])
    y0, y1 = int(y0 * 4), int((y1 + 1) * 4)
    if (y1 - y0) > .85 * h or (y1 - y0) < .15 * h:
        return None
    return {"w": w, "h": (y1 - y0) // 2 * 2, "x": 0, "y": y0, "note": "moving picture band between static UI (phone screen recording)"}


def make_proxy(path, crop, media):
    dst = os.path.join(media, "proxy.mp4")
    vf = ["-vf", f"crop={crop['w']}:{crop['h']}:{crop['x']}:{crop['y']}"] if crop else []
    run(["ffmpeg", "-v", "error", "-y", "-i", path, *vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-g", "12", "-an", dst])
    return dst


# ───────────────────────────── shots ─────────────────────────────
def detect_shots(path, dur, threshold):
    """Hard cuts as [start, end] pairs. A video with no cut is one shot."""
    cuts = []
    try:
        from scenedetect import detect, ContentDetector
        lst = detect(path, ContentDetector(threshold=threshold, min_scene_len=3))
        sec = lambda x: x.seconds if hasattr(type(x), "seconds") else x.get_seconds()
        cuts = [[round(sec(a), 3), round(sec(b), 3)] for a, b in lst]
    except ImportError:
        r = run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"scdet=t={threshold / 2}:s=1", "-f", "null", "-"])
        ts = [float(x) for x in re.findall(r"lavfi\.scd\.time:\s*([\d.]+)", r.stderr)]
        edges = [0.0] + ts + [dur]
        cuts = [[round(a, 3), round(b, 3)] for a, b in zip(edges, edges[1:]) if b - a > 0.05]
    return cuts or [[0.0, round(dur, 3)]]


def merge_boundaries(tr_rows, sd_cuts, dur):
    """Shots from ALL boundaries: the transition classifier's (hard + soft) plus any hard cut PySceneDetect saw that the
    classifier did not (cuts between similar-looking shots). Returns (shots [[a,b]...], entering transition per shot)."""
    rows = [dict(r) for r in tr_rows]
    for a, _ in sd_cuts[1:]:
        if not any(r["t_start"] - 0.15 <= a <= r["t_end"] + 0.15 for r in rows):
            rows.append({"id": 0, "kind": "hard_cut", "t_start": a, "t_end": a, "t_centre": a, "frames": 0, "duration_s": 0.0, "confidence": 0.7, "source": "scenedetect"})
    rows.sort(key=lambda r: r["t_centre"])
    for i, r in enumerate(rows, 1):
        r["id"] = i
    edges = [0.0] + [r["t_centre"] for r in rows] + [dur]
    shots = [[round(a, 3), round(b, 3)] for a, b in zip(edges, edges[1:]) if b - a > 0.04]
    enter = [None] + rows
    return shots, rows


# ───────────────────────────── per-shot motion + look ─────────────────────────────
def shot_details(path, spans, margins=None):
    """Per shot: global motion (optical flow -> push/pull/pan/tilt/roll + pace) and look (brightness, contrast, dark
    ratio, colourfulness, dominant colours). 'camera' here means whole-frame motion, not per-element motion."""
    import cv2
    out = []
    for i, (a0, b0) in enumerate(spans):
        # sample inside the shot: skip the half of each neighbouring transition that overlaps it
        mi, mo = (margins[i] if margins else (0.0, 0.0))
        a, b = (a0 + mi, b0 - mo) if (b0 - mo) - (a0 + mi) > 0.25 else (a0, b0)
        n = max(3, min(12, int((b - a) * 6)))
        ts = [a + (b - a) * (k + .5) / n for k in range(n)]
        grays, looks = [], []
        cap = cv2.VideoCapture(path)
        for t in ts:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
            if ok:
                sm = cv2.resize(f, (320, max(2, round(320 * f.shape[0] / f.shape[1]))))
                grays.append(cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)); looks.append(sm)
        cap.release()
        if len(grays) < 2:
            continue
        H_, W_ = grays[0].shape; yy, xx = np.mgrid[0:H_, 0:W_]; xc, yc = xx - W_ / 2, yy - H_ / 2
        tx = ty = zoom = rot = 0.0; used = 0
        for g0, g1 in zip(grays, grays[1:]):
            fl = cv2.calcOpticalFlowFarneback(g0, g1, None, .5, 3, 21, 3, 5, 1.2, 0)
            u, v = fl[..., 0], fl[..., 1]
            gx = cv2.Sobel(g0, cv2.CV_32F, 1, 0); gy = cv2.Sobel(g0, cv2.CV_32F, 0, 1)
            tex = np.hypot(gx, gy) > 40
            tex[: max(1, H_ // 25)] = False
            if tex.sum() < 200:
                continue
            uu, vv, xx_, yy_ = u[tex], v[tex], xc[tex], yc[tex]
            tx += float(np.median(uu)); ty += float(np.median(vv)); used += 1
            r2 = xx_ ** 2 + yy_ ** 2 + 1e-6
            zoom += float(np.median((uu * xx_ + vv * yy_) / r2)); rot += float(np.median((vv * xx_ - uu * yy_) / r2))
        span = (ts[-1] - ts[0]) or 1
        mv = {"pan_x": round(tx / W_ / span, 4), "tilt_y": round(ty / H_ / span, 4), "zoom": round(zoom / span, 4), "rotate": round(rot / span, 4)}
        kind = []
        if abs(mv["zoom"]) > 0.006: kind.append("push_in" if mv["zoom"] > 0 else "pull_out")
        if abs(mv["pan_x"]) > 0.008: kind.append("content_moves_right" if mv["pan_x"] > 0 else "content_moves_left")
        if abs(mv["tilt_y"]) > 0.008: kind.append("content_moves_down" if mv["tilt_y"] > 0 else "content_moves_up")
        if abs(mv["rotate"]) > 0.01: kind.append("roll")
        mv["kind"] = kind or ["static"]
        mv["speed"] = round(max(abs(mv["pan_x"]), abs(mv["tilt_y"]), abs(mv["zoom"]), abs(mv["rotate"])), 3)
        mv["pace"] = "still" if mv["speed"] < 0.006 else "slow" if mv["speed"] < 0.04 else "medium" if mv["speed"] < 0.12 else "fast"
        mv["textured_pairs"] = used
        px = np.concatenate([l.reshape(-1, 3) for l in looks]).astype(np.float32)
        lum = (0.114 * px[:, 0] + 0.587 * px[:, 1] + 0.299 * px[:, 2]) / 255
        rg = px[:, 2] - px[:, 1]; yb = 0.5 * (px[:, 2] + px[:, 1]) - px[:, 0]
        colorful = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)) / 255
        sample = px[:: max(1, len(px) // 4000)]
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        cv2.setRNGSeed(7)
        k = min(4, len(sample))
        _, lab, cen = cv2.kmeans(sample, k, None, crit, 2, cv2.KMEANS_PP_CENTERS)
        order = np.argsort(-np.bincount(lab.ravel(), minlength=k))
        dom = [{"hex": "#%02X%02X%02X" % (int(cen[j][2]), int(cen[j][1]), int(cen[j][0])), "share": round(float((lab.ravel() == j).mean()), 3)} for j in order]
        out.append({"shot": i + 1, "start": round(a0, 3), "end": round(b0, 3), "duration": round(b0 - a0, 3), "sampled": [round(a, 3), round(b, 3)], "motion": mv,
                    "look": {"brightness": round(float(lum.mean()), 3), "contrast": round(float(lum.std()), 3),
                             "dark_ratio": round(float((lum < 0.08).mean()), 3), "colourfulness": round(colorful, 3), "dominant": dom}})
    return out


# ───────────────────────────── per-frame series (energy, flashes) ─────────────────────────────
def frame_series(path):
    """Native-fps luminance + motion energy at 64px width. Energy = mean abs difference to the previous frame."""
    F, ts = read_frames(path, width=64, gray=True)
    if len(F) < 3:
        return {"t": [], "lum": [], "energy": []}
    F = F.astype(np.float32) / 255
    lum = F.mean((1, 2))
    en = np.r_[0.0, np.abs(np.diff(F, axis=0)).mean((1, 2))]
    return {"t": [round(float(t), 4) for t in ts], "lum": [round(float(x), 4) for x in lum], "energy": [round(float(x), 5) for x in en]}


def find_flashes(series):
    t, lum = series["t"], np.asarray(series["lum"])
    out = []
    for i in range(2, len(lum) - 2):
        ctx = np.r_[lum[i - 2:i], lum[i + 1:i + 3]]
        if lum[i] > 0.75 and lum[i] - ctx.min() > 0.3:
            if not out or t[i] - out[-1] > 0.5:
                out.append(round(t[i], 3))
    return out


# ───────────────────────────── audio ─────────────────────────────
def analyze_audio(path, info, media):
    if not info["has_audio"]:
        return {"present": False}
    import librosa
    raw = os.path.join(media, "_stereo.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "2", "-ar", "22050", raw])
    y, sr = librosa.load(raw, sr=22050, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    db = lambda x: float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12))
    L, R, M = db(y[0]), db(y[1]), db((y[0] + y[1]) / 2)
    phase_inverted = M < max(L, R) - 10
    mix = "pan=mono|c0=c0" if phase_inverted else "pan=mono|c0=0.5*c0+0.5*c1"
    wav = os.path.join(media, "audio.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-af", f"{mix},loudnorm=I=-14:TP=-1.5", "-ar", "44100", wav])
    os.remove(raw)
    y, sr = librosa.load(wav, sr=22050, mono=True)
    if db(y) < -45:
        return {"present": True, "silent": True, "levels_db": {"L": round(L, 1), "R": round(R, 1), "mono": round(M, 1)}, "phase_inverted": bool(phase_inverted),
                "note": "no usable sound: re-record with system audio on, or supply the audio file"}
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
    tempo = float(np.atleast_1d(tempo)[0]); beats = np.atleast_1d(beats)
    ibi = np.diff(beats); bpm = float(60 / np.median(ibi)) if len(ibi) else tempo
    on = librosa.onset.onset_strength(y=y, sr=sr)
    onset_t = librosa.onset.onset_detect(y=y, sr=sr, units="time")
    hop = sr // 2; w = [db(y[i:i + hop]) for i in range(0, len(y) - hop, hop)]
    return {"present": True, "silent": False, "levels_db": {"L": round(L, 1), "R": round(R, 1), "mono": round(M, 1)},
            "phase_inverted": bool(phase_inverted), "noise_floor_db": round(float(np.percentile(w, 10)), 1) if w else None,
            "bpm": round(bpm, 2), "beat_seconds": round(60 / bpm, 4), "first_beat": round(float(beats[0]), 3) if len(beats) else None,
            "beats": [round(float(b), 3) for b in beats], "onsets": [round(float(o), 3) for o in onset_t],
            "peak_candidates": peak_candidates(y, sr, beats), "grid": fit_grid(onset_t, len(y) / sr)}


def peak_candidates(y, sr, beats, n=3):
    """Where the music builds and then hits (loudness + onset strength + spectral fullness, z-scored and summed; the
    sharpest rise from the 2 s before to the 1 s after, bonus for a quieter stretch right before = the held breath).
    Numbers point; the analyst confirms by looking at dense frames around the time."""
    import librosa
    hop = sr // 4
    rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0]
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    bw = librosa.feature.spectral_bandwidth(y=y, sr=sr, hop_length=hop)[0]
    m = min(len(rms), len(onset), len(bw))
    if m < 24:
        return []
    z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    cur = z(20 * np.log10(rms[:m] + 1e-9)) + z(onset[:m]) + z(bw[:m])
    sm = np.convolve(cur, np.ones(4) / 4, mode="same")
    cand = []
    for i in range(8, m - 4):
        before, after = sm[i - 8:i].mean(), sm[i:i + 4].mean(); rise = after - before
        if rise < 0.8:
            continue
        cand.append((rise + 0.5 * max(0.0, before - float(sm[i - 8:i].min())) + 0.3 * after, i * 0.25, rise, after))
    cand.sort(reverse=True)
    picked = []
    for score, t, rise, after in cand:
        if len(beats):
            t = float(beats[np.argmin(np.abs(np.asarray(beats) - t))])
        if any(abs(t - p["t"]) < 6 for p in picked):
            continue
        picked.append({"t": round(t, 2), "rise": round(float(rise), 2), "level_after": round(float(after), 2), "kind": "drop" if rise >= 2.5 else "lift"})
        if len(picked) >= n:
            break
    return sorted(picked, key=lambda p: p["t"])


def fit_grid(onsets, dur, lo=60.0, hi=200.0):
    """Constant-tempo grid from onset times. For each candidate bpm the circular resultant length R of the onsets'
    phases says how well they sit on one grid (1 = all on grid). Best R wins, refined locally; ties between a tempo and
    its double are NOT resolved here (sub/super-harmonics fit equally on regular music): read `bpm` as 'a grid that
    fits', and halve/double by ear. Returns None when there are too few onsets."""
    o = np.asarray(onsets, float)
    if len(o) < 8:
        return None
    best = []
    for bpm in np.arange(lo, hi + 1e-9, 0.05):
        z = np.exp(2j * np.pi * o * bpm / 60.0).mean()
        best.append((abs(z), float(bpm), float(np.angle(z) / (2 * np.pi) * 60.0 / bpm)))
    R, bpm, off = max(best, key=lambda b: b[0])
    period = 60.0 / bpm; off = off % period
    beats = [round(float(off + k * period), 4) for k in range(int((dur - off) / period) + 1)]
    return {"bpm": round(bpm, 2), "offset": round(float(off), 4), "R": round(float(R), 3), "beats": beats}


def cut_beat_alignment(cuts, audio):
    """How tightly the edit rides the music. For each internal cut: signed offset (ms) to the nearest beat and nearest
    onset (negative = the cut lands *before* the beat, which editors do deliberately by ~1-3 frames)."""
    grid = audio.get("grid")
    use_grid = bool(grid and grid["R"] >= 0.6)
    src = grid["beats"] if use_grid else audio.get("beats")
    if not src:
        return None
    beats, onsets = np.asarray(src), np.asarray(audio.get("onsets") or src)
    rows = []
    for a, _ in cuts[1:]:
        ob = float(a - beats[np.argmin(np.abs(beats - a))]); oo = float(a - onsets[np.argmin(np.abs(onsets - a))])
        rows.append({"cut": a, "to_beat_ms": round(ob * 1000), "to_onset_ms": round(oo * 1000)})
    if not rows:
        return None
    tol = 70
    return {"beat_source": "fitted_grid" if use_grid else "librosa_beat_track", "cuts": rows, "on_beat_ratio": round(sum(1 for r in rows if abs(r["to_beat_ms"]) <= tol) / len(rows), 2),
            "on_onset_ratio": round(sum(1 for r in rows if abs(r["to_onset_ms"]) <= tol) / len(rows), 2), "tolerance_ms": tol,
            "median_offset_ms": int(np.median([r["to_beat_ms"] for r in rows]))}


# ───────────────────────────── sheets (PNG) ─────────────────────────────
def _grid(tiles, cols, pad=4, bg=24):
    h, w = tiles[0].shape[:2]
    rows = -(-len(tiles) // cols)
    canvas = np.full((rows * (h + pad) + pad, cols * (w + pad) + pad, 3), bg, np.uint8)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        canvas[pad + r * (h + pad): pad + r * (h + pad) + h, pad + c * (w + pad): pad + c * (w + pad) + w] = t
    return canvas


def sheet_overview(path, info, cuts, out_dir, every=1.0, tile_w=None):
    """One frame per `every` seconds with timecode; a coloured top bar marks the frame that starts a new shot."""
    portrait = info["height"] > info["width"]
    tile_w = tile_w or (170 if portrait else 280); cols = 10 if portrait else 6
    starts = {round(a, 2) for a, _ in cuts[1:]}
    times = np.arange(0, info["duration"] - 0.02, every)
    F, ts = read_frames(path, fps=1 / every, width=tile_w)
    tiles = []
    for i, f in enumerate(F[: len(times)]):
        t = i * every
        f = tile_label(f, f"{tc(t)}", size=12)
        if any(abs(t - s) < every / 2 for s in starts):
            f[:5] = (60, 60, 255)
        tiles.append(f)
    per = cols * (6 if portrait else 8); pages = []
    for p, k in enumerate(range(0, len(tiles), per)):
        pages.append(save_png(_grid(tiles[k:k + per], cols), os.path.join(out_dir, f"overview_{every:g}s_p{p + 1}.png")))
    return pages


def sheet_shots(path, info, details, out_dir):
    """Per shot: first / middle / last frame + a caption with what was measured. This is the 'shot list' picture."""
    portrait = info["height"] > info["width"]; tile_w = 190 if portrait else 300
    rows = []
    for d in details:
        a, b = d["start"], d["end"]; eps = 1 / (info["fps"] or 30)
        F, _ = read_frames(path, max(0, a), b, fps=None, width=tile_w)
        if not len(F):
            continue
        idx = [0, len(F) // 2, len(F) - 1]
        tiles = [tile_label(F[j], f"{tc(a + j * eps)}", size=11) for j in idx]
        ti = d.get("transition_in", {})
        cap = (f"S{d['shot']:02d}  in:{ti.get('kind', '-')} {a:.2f}-{b:.2f}s ({d['duration']:.2f}s)  {'/'.join(d['motion']['kind'])} {d['motion']['pace']}  "
               f"bright {d['look']['brightness']} dark {d['look']['dark_ratio']}  " + " ".join(c["hex"] for c in d["look"]["dominant"][:3]))
        bar = np.full((22, sum(t.shape[1] for t in tiles) + 8, 3), 24, np.uint8)
        from PIL import Image, ImageDraw
        im = Image.fromarray(bar); ImageDraw.Draw(im).text((4, 4), cap, fill=(255, 220, 120), font=font(12)); bar = np.asarray(im).copy()
        strip = np.hstack(tiles)
        if strip.shape[1] != bar.shape[1]:
            strip = np.pad(strip, ((0, 0), (0, bar.shape[1] - strip.shape[1]), (0, 0)), constant_values=24)
        rows.append(np.vstack([bar, strip]))
    pages = []; per = 6 if portrait else 8
    for p, k in enumerate(range(0, len(rows), per)):
        chunk = rows[k:k + per]; w = max(r.shape[1] for r in chunk)
        chunk = [np.pad(r, ((0, 6), (0, w - r.shape[1]), (0, 0)), constant_values=24) for r in chunk]
        pages.append(save_png(np.vstack(chunk), os.path.join(out_dir, f"shots_p{p + 1}.png")))
    return pages


def chart_rhythm(series, cuts, audio, flashes, out_path, dur, trows=None):
    """Motion energy over time with cuts (red), beats (grey ticks) and flashes (yellow). One look = the edit's rhythm."""
    from PIL import Image, ImageDraw
    W, H, L, B = 1400, 360, 50, 40
    im = Image.new("RGB", (W, H), (24, 24, 28)); d = ImageDraw.Draw(im); f = font(12)
    en = np.asarray(series["energy"]); t = np.asarray(series["t"])
    if not len(en):
        return None
    top = max(float(np.percentile(en, 99.5)), 1e-4)
    X = lambda s: L + (W - L - 10) * s / max(dur, 1e-3); Y = lambda v: H - B - (H - B - 20) * min(v / top, 1.0)
    for b in (audio.get("beats") or []):
        d.line([(X(b), H - B), (X(b), H - B + 8)], fill=(120, 120, 130))
    pts = [(X(a), Y(v)) for a, v in zip(t, en)]
    if len(pts) > 1:
        d.line(pts, fill=(110, 200, 255), width=1)
    for r in (trows or [{"t_centre": a, "kind": "hard_cut", "t_start": a, "t_end": a} for a, _ in cuts[1:]]):
        if r["kind"] in ("hard_cut", "flash_cut"):
            d.line([(X(r["t_centre"]), 14), (X(r["t_centre"]), H - B)], fill=(255, 80, 80), width=1)
        else:   # soft transition: a band over its duration
            d.rectangle([X(r["t_start"]), 14, max(X(r["t_end"]), X(r["t_start"]) + 2), H - B], outline=(255, 150, 60), fill=(70, 45, 20))
    for a in flashes:
        d.line([(X(a), 14), (X(a), H - B)], fill=(255, 220, 60), width=2)
    for s in range(0, int(dur) + 1, max(1, int(dur // 14) or 1)):
        d.text((X(s) - 8, H - B + 12), f"{s}s", fill=(200, 200, 200), font=f)
    d.text((L, 2), "motion energy  |  red = hard cut  orange band = soft transition  yellow = flash  grey ticks = beats", fill=(220, 220, 220), font=f)
    os.makedirs(os.path.dirname(out_path), exist_ok=True); im.save(out_path)
    return out_path


# ───────────────────────────── ledger ─────────────────────────────
def seed_ledger(rep, out):
    """Auto-observed facts only. 'observed' = a measurement a tool made, with its evidence file. The analyst adds
    'inferred' (with reasons) and 'unknown' entries; nothing here claims intent."""
    L = []
    def add(id_, claim, kind, ev, conf="measured", **kw):
        L.append({"id": id_, "claim": claim, "kind": kind, "evidence": ev, "confidence": conf, **kw})
    v = rep["video"]
    add("V1", f"Frame {v['width']}x{v['height']} @ {v['fps']} fps, {v['duration']:.2f}s", "observed", ["report.json#video"])
    p = rep["pacing"]
    add("E1", f"{p['count']} shots; mean {p['mean_shot_s']}s, shortest {p['shortest_s']}s, longest {p['longest_s']}s", "observed",
        ["report.json#shots", "sheets/shots_p1.png"])
    soft = [t for t in rep["transitions"] if t["kind"] not in ("hard_cut", "flash_cut")]
    add("T1", f"{len(rep['transitions'])} boundaries: " + ", ".join(f"{k} x{n}" for k, n in sorted(collections.Counter(t['kind'] for t in rep['transitions']).items())), "observed",
        ["report.json#transitions", "transitions/transitions.json"], conf="measured; names are what the pixels did, not preset names",
        limits="custom AE transitions often classify as unknown / wipe_or_push (confidence < 0.5): look at the burst PNG")
    for t in soft:
        if t["confidence"] < 0.5:
            add(f"T{t['id']}", f"boundary at {t['t_centre']}s classified {t['kind']} with low confidence", "unknown", ["transitions/" + t["burst"]] if t.get("burst") else ["transitions/transitions.json"], next="name it by eye from the burst PNG, then record as inferred")
    if rep["audio"].get("bpm"):
        a = rep["audio"]
        g = a.get("grid")
        add("A1", f"Tempo: librosa ~{a['bpm']} bpm" + (f"; steady grid fits at {g['bpm']} bpm (offset {g['offset']}s, R={g['R']})" if g else ""), "derived", ["report.json#audio"], conf="medium",
            limits="halve/double ambiguity on regular music; rubato or sparse music has no grid (R < 0.6): then cut-on-beat uses librosa beats")
    ca = rep.get("cut_beat_alignment")
    if ca:
        add("E2", f"{int(ca['on_beat_ratio'] * 100)}% of cuts land within {ca['tolerance_ms']} ms of a beat; median offset {ca['median_offset_ms']} ms", "derived", ["report.json#cut_beat_alignment", "sheets/rhythm.png"], method="signed offset from each hard cut to nearest beat/onset", limits="soft transitions are not counted as cuts")
    if rep.get("flashes"):
        add("F1", f"Flash frames at {rep['flashes']}", "observed", ["report.json#flashes", "sheets/rhythm.png"])
    for pk in rep["audio"].get("peak_candidates", []):
        add(f"P@{pk['t']}", f"Audio {pk['kind']} candidate at {pk['t']}s", "inferred", ["report.json#audio.peak_candidates"], conf="low",
            why="audio-only heuristic (loudness + onset + spectral fullness rise); the visual build/hit is not yet confirmed and the cue may be a section change rather than a hit",
            next="confirm with burst contact sheet around this time; then record the visual build/hit/hold")
    add("U1", "Element-level motion (what moves, easing, timing) is not measured at depth <= 3", "unknown", [], next="motion_trace.py on chosen elements")
    add("U2", "Text content, fonts and typographic treatment are not extracted automatically", "unknown", [], next="read the shot sheets / bursts; OCR is optional")
    dump_json({"version": 1, "ledger": L}, os.path.join(out, "ledger.json"))
    return L


def digest(rep, out):
    p, v, a = rep["pacing"], rep["video"], rep["audio"]
    L = [f"# Analysis digest — {os.path.basename(rep['input'])}", "",
         f"- **Frame**: {v['width']}x{v['height']} @ {v['fps']} fps · {v['duration']:.2f}s" + (f" · crop {rep['crop']['w']}x{rep['crop']['h']} ({rep['crop']['note']})" if rep["crop"] else ""),
         f"- **Edit**: {p['count']} shots · mean {p['mean_shot_s']}s · shortest {p['shortest_s']}s · longest {p['longest_s']}s"
         + (f" · mean {p['mean_shot_beats']} beats" if p.get("mean_shot_beats") else ""),
         ]
    if a.get("bpm"):
        ca = rep.get("cut_beat_alignment") or {}
        g = a.get("grid") or {}
        L.append(f"- **Music**: librosa ~{a['bpm']} bpm (first beat {a['first_beat']}s)" + (f" · fitted grid {g['bpm']} bpm, offset {g['offset']}s, R={g['R']}" if g else "")
                 + f" · cuts on beat {int((ca.get('on_beat_ratio') or 0) * 100)}% (±{ca.get('tolerance_ms')} ms, {ca.get('beat_source')}), median offset {ca.get('median_offset_ms')} ms")
        L.append("- **Peak candidates**: " + (", ".join(f"{x['t']}s {x['kind']}" for x in a.get("peak_candidates", [])) or "none"))
    elif a.get("silent"):
        L.append("- **Audio**: silent — " + a["note"])
    else:
        L.append("- **Audio**: none")
    if rep.get("flashes"):
        L.append(f"- **Flashes**: {rep['flashes']}")
    ls = rep.get("look_summary")
    if ls:
        L.append(f"- **Look**: low-key shots {int(ls['low_key_shots'] * 100)}% · moving-motion shots {int(ls['moving_shots'] * 100)}% · mean brightness {ls['mean_brightness']} · global motion kinds {ls['motion_kinds']}")
    L += ["", "## Sheets", *[f"- `{s}`" for s in rep["sheets"]], "",
          "## Shot list (measured)", "", "| # | in via | start | dur | motion | pace | bright | dark | colours |", "|---|---|---|---|---|---|---|---|---|"]
    for d in rep["shot_details"]:
        ti = d.get("transition_in", {})
        L.append(f"| {d['shot']} | {ti.get('kind', '-')} ({ti.get('duration_s', 0)}s) | {d['start']:.2f} | {d['duration']:.2f} | {'/'.join(d['motion']['kind'])} | {d['motion']['pace']} | {d['look']['brightness']} | {d['look']['dark_ratio']} | {' '.join(c['hex'] for c in d['look']['dominant'][:3])} |")
    L += ["", "## Transitions (dense bursts in `transitions/`)", "", "| # | kind | t | frames | confidence | burst |", "|---|---|---|---|---|---|"]
    for t in rep["transitions"]:
        L.append(f"| {t['id']} | {t['kind']} | {t['t_start']}-{t['t_end']}s | {t['frames']} | {t['confidence']} | `transitions/{t.get('burst', '-')}` |")
    L += ["", "> Numbers point, eyes decide. Open the sheets, then write `STYLE.md` (what you *see*) and extend `ledger.json`."]
    with open(os.path.join(out, "DIGEST.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# ───────────────────────────── main ─────────────────────────────
def cache_key(src):
    h = hashlib.sha1(f"v{ANALYZE_VERSION}|".encode())
    if os.path.isfile(src):
        size = os.path.getsize(src); h.update(str(size).encode())
        with open(src, "rb") as f:
            h.update(f.read(4 << 20))
            if size > 8 << 20:
                f.seek(-(4 << 20), 2); h.update(f.read())
    else:
        h.update(src.strip().encode())
    return h.hexdigest()[:16]


def analyze(src, out, threshold=22.0, no_audio=False, every=1.0):
    media = os.path.join(out, "_media"); sheets_dir = os.path.join(out, "sheets")
    os.makedirs(sheets_dir, exist_ok=True)
    source = fetch(src, media)
    info = probe(source)
    if not info["width"]:
        sys.exit("no video stream found")
    crop = detect_crop(source, info["duration"], info["width"], info["height"]) or ui_strip_crop(source, info["duration"], info["width"], info["height"])
    vid = make_proxy(source, crop, media) if crop else source
    vinfo = probe(vid)
    sd_cuts = detect_shots(vid, vinfo["duration"], threshold)
    tr = transitions_mod.analyze(vid, os.path.join(out, "transitions"), bursts=True)
    cuts, trows = merge_boundaries(tr["boundaries"], sd_cuts, vinfo["duration"])
    lens = [b - a for a, b in cuts]
    series = frame_series(vid)
    flashes = find_flashes(series)
    audio = {"present": False} if no_audio else analyze_audio(source, info, media)
    half = lambda r: (r["duration_s"] / 2 + 0.03) if r else 0.0
    margins = [(half(trows[k - 1]) if k > 0 else 0.0, half(trows[k]) if k < len(trows) else 0.0) for k in range(len(cuts))]
    details = shot_details(vid, cuts, margins)
    for d in details:   # the boundary that brings each shot in
        enter = next((r for r in trows if abs(r["t_centre"] - d["start"]) < 0.04), None)
        d["transition_in"] = {"kind": enter["kind"], "duration_s": enter["duration_s"], "confidence": enter["confidence"]} if enter else {"kind": "start", "duration_s": 0.0, "confidence": 1.0}
    rep = {"input": src, "source": os.path.relpath(source, out), "analysed": os.path.relpath(vid, out), "video": info, "crop": crop,
           "shots": cuts, "transitions": trows, "shots_hard_cuts_only": sd_cuts, "pacing": {"count": len(cuts), "mean_shot_s": round(sum(lens) / len(lens), 2), "shortest_s": round(min(lens), 2), "longest_s": round(max(lens), 2)},
           "audio": audio, "shot_details": details, "flashes": flashes,
           "energy": {"t": series["t"][::1], "energy": series["energy"], "lum": series["lum"]}}
    if audio.get("beat_seconds"):
        rep["pacing"]["mean_shot_beats"] = round(rep["pacing"]["mean_shot_s"] / audio["beat_seconds"], 1)
        rep["cut_beat_alignment"] = cut_beat_alignment(cuts, audio)
    if details:
        rep["look_summary"] = {"low_key_shots": round(sum(1 for x in details if x["look"]["dark_ratio"] > 0.5) / len(details), 2),
                               "moving_shots": round(sum(1 for x in details if x["motion"]["kind"] != ["static"]) / len(details), 2),
                               "mean_brightness": round(sum(x["look"]["brightness"] for x in details) / len(details), 3),
                               "motion_kinds": sorted({k for x in details for k in x["motion"]["kind"]})}
    sheets = sheet_overview(vid, vinfo, cuts, sheets_dir, every=every) + sheet_shots(vid, vinfo, details, sheets_dir)
    r = chart_rhythm(series, cuts, audio, flashes, os.path.join(sheets_dir, "rhythm.png"), vinfo["duration"], trows)
    if r:
        sheets.append(r)
    rep["sheets"] = [os.path.relpath(s, out) for s in sheets]
    dump_json(rep, os.path.join(out, "report.json"))
    seed_ledger(rep, out)
    digest(rep, out)
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("--out", required=True)
    ap.add_argument("--cut-threshold", type=float, default=22.0, help="ContentDetector threshold; lower finds more (softer) cuts")
    ap.add_argument("--no-audio", action="store_true"); ap.add_argument("--every", type=float, default=1.0, help="seconds between overview tiles")
    a = ap.parse_args()
    rep = analyze(a.src, a.out, a.cut_threshold, a.no_audio, a.every)
    p = rep["pacing"]
    print(f"video   {rep['video']['width']}x{rep['video']['height']} {rep['video']['fps']}fps {rep['video']['duration']:.2f}s" + (f"  crop->{rep['crop']['w']}x{rep['crop']['h']}" if rep["crop"] else ""))
    print(f"shots   {p['count']}  mean {p['mean_shot_s']}s  min {p['shortest_s']}s  max {p['longest_s']}s")
    au = rep["audio"]
    if au.get("bpm"):
        ca = rep.get("cut_beat_alignment") or {}
        g = au.get("grid") or {}
        print(f"audio   librosa {au['bpm']} bpm | grid {g.get('bpm')} bpm off {g.get('offset')}s R={g.get('R')} | cuts-on-beat {ca.get('on_beat_ratio')} ({ca.get('beat_source')}) | peaks {[(x['t'], x['kind']) for x in au['peak_candidates']]}")
    else:
        print("audio  ", "silent" if au.get("silent") else "none")
    if rep["flashes"]:
        print("flashes", rep["flashes"])
    for s in rep["sheets"]:
        print("sheet  ", os.path.join(a.out, s))
    print("wrote  ", os.path.join(a.out, "report.json"), "+ ledger.json + DIGEST.md")


if __name__ == "__main__":
    main()
