#!/usr/bin/env python3
"""qa_check.py — find the motion defects stills can't show, in a rendered reel (ours, before delivery).

    python3 tools/qa_check.py out/video.mp4 --out out/check/qa [--from 0 --to 30] [--freeze 1.0]

Flags, per frame at 160x96:
  freeze   a stretch with no change longer than --freeze seconds (fine on a designed hold; a bug elsewhere)
  black    near-black frames inside the film, and a hard cut to black at the very end
  flash    near-white frames (fine when designed, but never to hide a moment that should be seen)
  cuts     every hard cut (compare with the plan's shot list)
Writes <out>/qa.json and a dense strip per flag (<out>/<kind>_<time>.png): OPEN THEM.
Not detected, by design: pops (a pose/prop swapped with no in-between). Frame differences cannot tell a pop from a
wipe or caption change: find them with `contact_sheet.py burst` at native fps over every action.

Descends from ReelMimic's motion_check.py (MIT).
"""
import argparse, json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import probe, read_frames, dump_json
import contact_sheet

G = 8


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--out", required=True)
    ap.add_argument("--from", dest="a", type=float, default=0.0); ap.add_argument("--to", dest="b", type=float, default=None)
    ap.add_argument("--freeze", type=float, default=1.0)
    a = ap.parse_args()
    info = probe(a.video); fps = info["fps"] or 30
    F, ts = read_frames(a.video, a.a, a.b, width=160, gray=True)
    if len(F) < 3:
        sys.exit("no frames")
    F = F.astype(np.float32) / 255; H = F.shape[1]; W = F.shape[2]
    lum = F.mean((1, 2)); d = np.abs(np.diff(F, axis=0)); whole = d.mean((1, 2))
    cells = d[:, :H // G * G, :W // G * G].reshape(len(d), G, H // G, G, W // G).mean((2, 4))
    big = (cells > 0.1).mean((1, 2))
    cuts = [round(ts[i + 1], 3) for i in range(len(d)) if big[i] > 0.5 and whole[i] > 0.1]
    freezes, run = [], 0
    for i in range(len(d) + 1):
        if i < len(d) and whole[i] < 0.0015:
            run += 1
        else:
            if run / fps >= a.freeze:
                freezes.append({"from": round(ts[i - run], 3), "to": round(ts[min(i, len(ts) - 1)], 3), "s": round(run / fps, 2)})
            run = 0
    black, white = [], []
    for i, v in enumerate(lum):
        if v < 0.04:
            if black and ts[i] - black[-1]["to"] <= 1.5 / fps:
                black[-1]["to"] = round(ts[i], 3)
            else:
                black.append({"from": round(ts[i], 3), "to": round(ts[i], 3)})
        if v > 0.92 and (not white or ts[i] - white[-1] > 0.5):
            white.append(round(ts[i], 3))
    tail = lum[-int(fps * 0.5):]
    end_hard_black = bool(lum[-1] < 0.04 and len(tail) > 3 and tail[0] > 0.12 and np.min(np.diff(tail)) < -0.1)
    rep = {"video": a.video, "fps": fps, "frames": int(len(F)), "cuts": cuts, "freezes": freezes, "black": [b for b in black if b["from"] > a.a + 0.2],
           "white_flash": white, "end_hard_cut_to_black": end_hard_black,
           "note": "open each strip; pops are not detected: check every action with `contact_sheet.py burst`"}
    os.makedirs(a.out, exist_ok=True)
    for z in freezes:
        c = (z["from"] + z["to"]) / 2; contact_sheet.burst(a.video, f"{max(c - 0.2, 0):.3f}:{c + 0.2:.3f}", os.path.join(a.out, f"freeze_{z['from']:.2f}.png"), cols=12, w=120)
    for b in rep["black"]:
        contact_sheet.burst(a.video, f"{max(b['from'] - 0.15, 0):.3f}:{b['from'] + 0.15:.3f}", os.path.join(a.out, f"black_{b['from']:.2f}.png"), cols=10, w=120)
    dump_json(rep, os.path.join(a.out, "qa.json"))
    print(f"cuts {len(cuts)}  freezes {len(freezes)}  black {len(rep['black'])}  white {len(white)}  end_hard_black {end_hard_black}")
    for z in freezes:
        print(f"  freeze {z['from']:.2f}-{z['to']:.2f}s ({z['s']}s)")
    print("wrote", os.path.join(a.out, "qa.json"))


if __name__ == "__main__":
    main()
