#!/usr/bin/env python3
"""contact_sheet.py — PNG contact sheets you can LOOK at. Stills can't show motion; a moment is the frames around it.

    # dense, frame-accurate strip of a moment (native fps unless --fps): use around cuts, peaks, hits, transitions
    python3 tools/contact_sheet.py burst VIDEO --range 12.0:13.2 --out sheets/peak_1.png
    # our film (bottom) against the reference (top), same number of samples, matching times
    python3 tools/contact_sheet.py burst OURS.mp4 --range 4.0:5.0 --vs REF.mp4 --vs-range 6.0:7.0 --out out/check/hit_vs_ref.png
    # evenly spaced overview of any stretch
    python3 tools/contact_sheet.py uniform VIDEO --every 0.5 --range 0:6 --out sheets/intro.png
    # one full-resolution frame (optionally with a numbered 9x9 grid for tools/locate.py)
    python3 tools/contact_sheet.py frame VIDEO --at 3.2 --out sheets/f_3.20.png [--grid]

Every tile is stamped with its time and frame number. `--w` sets tile width (default 200; vertical reels read well at 150-200).
"""
import argparse, os, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import probe, read_frames, tile_label, save_png, font


def _rng(s, default):
    if not s:
        return default
    a, b = s.split(":"); return float(a), float(b)


def _bands(rows, labels, cols, pad=4):
    """rows: list of lists of tiles. returns one canvas; labels are drawn in a left gutter."""
    h, w = rows[0][0].shape[:2]
    gut = 54 if any(labels) else 0
    n_rows = len(rows)
    canvas = np.full((n_rows * (h + pad) + pad, gut + cols * (w + pad) + pad, 3), 24, np.uint8)
    from PIL import Image, ImageDraw
    im = Image.fromarray(canvas); d = ImageDraw.Draw(im); f = font(13)
    for r, (row, lab) in enumerate(zip(rows, labels)):
        y = pad + r * (h + pad)
        if lab:
            d.text((4, y + h // 2 - 7), lab, fill=(255, 200, 80) if lab == "REF" else (120, 220, 255), font=f)
    canvas = np.asarray(im).copy()
    for r, row in enumerate(rows):
        y = pad + r * (h + pad)
        for c, t in enumerate(row):
            x = gut + pad + c * (w + pad)
            canvas[y:y + h, x:x + w] = t
    return canvas


def burst(video, rng, out, fps=None, cols=12, w=200, vs=None, vs_rng=None, max_frames=240):
    info = probe(video); a, b = _rng(rng, (0, info["duration"]))
    F, ts = read_frames(video, a, b, fps=fps, width=w)
    if len(F) > max_frames:
        step = -(-len(F) // max_frames); F, ts = F[::step], ts[::step]
        print(f"note: {step}x thinned to {len(F)} frames (use a shorter --range for every frame)")
    nfps = fps or info["fps"] or 30
    ours = [tile_label(f, f"{t:.3f}s f{int(round(t * nfps))}", size=11) for f, t in zip(F, ts)]
    rows, labels = [], []
    ref_rows = []
    if vs:
        ra, rb = _rng(vs_rng, (a, b))
        rinfo = probe(vs); n = len(F)
        times = np.linspace(ra, rb - 1 / (rinfo["fps"] or 30), n)
        RF, _ = read_frames(vs, ra, rb, fps=n / max(rb - ra, 1e-3), width=w)
        if not len(RF):
            sys.exit("reference range has no frames")
        if np.mean([r.max() < 30 for r in RF]) > 0.8:
            sys.exit("reference tiles are black: wrong file or time range (use the analysed proxy, not the raw screen recording)")
        RF = list(RF[:n]) + [RF[-1]] * max(0, n - len(RF))
        ref_rows = [tile_label(f, f"{t:.3f}s", size=11) for f, t in zip(RF, times)]
    for k in range(0, len(ours), cols):
        if vs:
            rows.append(ref_rows[k:k + cols] + [np.zeros_like(ours[0])] * (cols - len(ref_rows[k:k + cols]))); labels.append("REF")
        rows.append(ours[k:k + cols] + [np.zeros_like(ours[0])] * (cols - len(ours[k:k + cols]))); labels.append("OURS" if vs else "")
    save_png(_bands(rows, labels, cols), out)
    print(f"wrote {out}  ({len(ours)} frames, {a:.3f}-{b:.3f}s{' vs reference' if vs else ''})")
    return out


def uniform(video, every, rng, out, cols=8, w=240):
    info = probe(video); a, b = _rng(rng, (0, info["duration"]))
    F, ts = read_frames(video, a, b, fps=1 / every, width=w)
    tiles = [tile_label(f, f"{a + i * every:.2f}s", size=12) for i, f in enumerate(F)]
    rows = [tiles[k:k + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[k:k + cols])) for k in range(0, len(tiles), cols)]
    save_png(_bands(rows, [""] * len(rows), cols), out)
    print(f"wrote {out}  ({len(tiles)} tiles)")


def draw_grid(img, n=9, number=True):
    """Numbered vertical (gv) and horizontal (gh) strips; the locate protocol picks strips, never coordinates."""
    h, w = img.shape[:2]; o = img.copy()
    for i in range(1, n):
        cv2.line(o, (int(w * i / n), 0), (int(w * i / n), h), (0, 255, 255), 1); cv2.line(o, (0, int(h * i / n)), (w, int(h * i / n)), (0, 255, 255), 1)
    if number:
        for i in range(n):
            for (x, y) in ((int(w * (i + .5) / n), 16), (4, int(h * (i + .5) / n) + 5)):
                cv2.putText(o, str(i + 1), (x - 5 if y == 16 else x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(o, str(i + 1), (x - 5 if y == 16 else x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)
    return o


def frame(video, at, out, grid=False):
    info = probe(video)
    F, ts = read_frames(video, max(at, 0), max(at, 0) + 1.5 / (info["fps"] or 30))
    if not len(F):
        sys.exit("no frame at that time")
    img = F[0]
    save_png(draw_grid(img) if grid else img, out)
    print(f"wrote {out}  ({img.shape[1]}x{img.shape[0]}, t={ts[0]:.3f}s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("burst"); p.add_argument("video"); p.add_argument("--range", required=True); p.add_argument("--out", required=True)
    p.add_argument("--fps", type=float); p.add_argument("--cols", type=int, default=12); p.add_argument("--w", type=int, default=200)
    p.add_argument("--vs"); p.add_argument("--vs-range")
    p = sub.add_parser("uniform"); p.add_argument("video"); p.add_argument("--every", type=float, default=0.5); p.add_argument("--range"); p.add_argument("--out", required=True)
    p.add_argument("--cols", type=int, default=8); p.add_argument("--w", type=int, default=240)
    p = sub.add_parser("frame"); p.add_argument("video"); p.add_argument("--at", type=float, required=True); p.add_argument("--out", required=True); p.add_argument("--grid", action="store_true")
    a = ap.parse_args()
    if a.cmd == "burst":
        burst(a.video, a.range, a.out, a.fps, a.cols, a.w, a.vs, a.vs_range)
    elif a.cmd == "uniform":
        uniform(a.video, a.every, a.range, a.out, a.cols, a.w)
    else:
        frame(a.video, a.at, a.out, a.grid)


if __name__ == "__main__":
    main()
