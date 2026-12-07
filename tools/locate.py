#!/usr/bin/env python3
"""locate.py — find "X" in a frame WITHOUT eyeballing pixel coordinates (numbered-strip protocol).

    python3 tools/contact_sheet.py frame VIDEO --at 3.2 --out w/f.png          # 1. get a full-res frame
    python3 tools/locate.py overlay w/f.png --out w/g                          # 2. READ w/g/gv.png + w/g/gh.png, list EVERY strip the target touches
    python3 tools/locate.py region  w/f.png --vids 4,5 --hids 6,7 --out w/g    # 3. READ w/g/gc.png (cropped + upscaled, finer 6x6 grid), pick strips again
    python3 tools/locate.py final   w/f.png --region w/g/region.json --vids 3,4 --hids 3,4     # 4. -> {box, center} normalised 0..1 and in pixels
    python3 tools/locate.py mark    w/f.png --box x0,y0,x1,y1 --out w/g/check.png              # 5. READ it. Red box ON the target -> done.

Why: vision models regress pixel coordinates poorly on cluttered frames (ReelMimic measured ~16-24% centre error for weak
models) but pick numbered strips reliably (~2-4% after two stages). Never skip the final `mark` look: it turns a silent
miss into one cheap retry. If several things match the description, make the description unique FIRST.

The box feeds tools/motion_trace.py --bbox (original pixels: x,y,w,h = x0,y0,x1-x0,y1-y0).
Method credit: ReelMimic / HyperFrames motion-graphics `grounding/PROTOCOL.md` (Apache-2.0), reimplemented in Python.
"""
import argparse, json, os, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contact_sheet import draw_grid


def _strips(img, n):
    h, w = img.shape[:2]
    return [int(round(w * i / n)) for i in range(n + 1)], [int(round(h * i / n)) for i in range(n + 1)]


def _ids(s):
    return sorted(int(x) for x in s.split(","))


def overlay(path, out, n=9):
    img = cv2.imread(path); os.makedirs(out, exist_ok=True)
    h, w = img.shape[:2]
    gv, gh = img.copy(), img.copy()
    for i in range(1, n):
        cv2.line(gv, (int(w * i / n), 0), (int(w * i / n), h), (0, 255, 255), 2); cv2.line(gh, (0, int(h * i / n)), (w, int(h * i / n)), (0, 255, 255), 2)
    for i in range(n):
        for im, (x, y) in ((gv, (int(w * (i + .5) / n) - 8, 30)), (gh, (6, int(h * (i + .5) / n) + 10))):
            cv2.putText(im, str(i + 1), (x, y), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 5, cv2.LINE_AA)
            cv2.putText(im, str(i + 1), (x, y), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(out, "gv.png"), gv); cv2.imwrite(os.path.join(out, "gh.png"), gh)
    print(f"wrote {out}/gv.png (vertical strips 1-{n}) and gh.png (horizontal strips 1-{n}). Read both; list every strip the target touches.")


def region(path, vids, hids, out, n=9, pad=0.4):
    img = cv2.imread(path); h, w = img.shape[:2]
    xs, ys = _strips(img, n)
    x0 = max(0, xs[vids[0] - 1] - int(pad * w / n)); x1 = min(w, xs[vids[-1]] + int(pad * w / n))
    y0 = max(0, ys[hids[0] - 1] - int(pad * h / n)); y1 = min(h, ys[hids[-1]] + int(pad * h / n))
    crop = img[y0:y1, x0:x1]
    scale = max(1.0, 900 / max(crop.shape[:2]))
    big = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, "gc.png"), draw_grid(big, 6))
    json.dump({"x0": x0, "y0": y0, "x1": x1, "y1": y1}, open(os.path.join(out, "region.json"), "w"))
    print(f"region px ({x0},{y0})-({x1},{y1}); wrote {out}/gc.png (6x6 grid on the crop) and region.json. Pick strips again.")


def final(path, reg, vids, hids, n=6):
    img = cv2.imread(path); H, W = img.shape[:2]
    r = json.load(open(reg)); rw, rh = r["x1"] - r["x0"], r["y1"] - r["y0"]
    box = [r["x0"] + rw * (vids[0] - 1) / n, r["y0"] + rh * (hids[0] - 1) / n, r["x0"] + rw * vids[-1] / n, r["y0"] + rh * hids[-1] / n]
    box = [round(v, 1) for v in box]
    res = {"box_px": box, "center_px": [round((box[0] + box[2]) / 2, 1), round((box[1] + box[3]) / 2, 1)],
           "box_norm": [round(box[0] / W, 4), round(box[1] / H, 4), round(box[2] / W, 4), round(box[3] / H, 4)],
           "bbox_xywh": [int(box[0]), int(box[1]), int(box[2] - box[0]), int(box[3] - box[1])]}
    print(json.dumps(res))
    print("now run `mark` and LOOK at it before using this box")
    return res


def mark(path, box, out):
    img = cv2.imread(path); x0, y0, x1, y1 = [int(float(v)) for v in box.split(",")]
    cv2.rectangle(img, (x0, y0), (x1, y1), (0, 0, 255), 3)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); cv2.imwrite(out, img)
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("overlay"); p.add_argument("image"); p.add_argument("--out", required=True)
    p = sub.add_parser("region"); p.add_argument("image"); p.add_argument("--vids", required=True); p.add_argument("--hids", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("final"); p.add_argument("image"); p.add_argument("--region", required=True); p.add_argument("--vids", required=True); p.add_argument("--hids", required=True)
    p = sub.add_parser("mark"); p.add_argument("image"); p.add_argument("--box", required=True); p.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "overlay": overlay(a.image, a.out)
    elif a.cmd == "region": region(a.image, _ids(a.vids), _ids(a.hids), a.out)
    elif a.cmd == "final": final(a.image, a.region, _ids(a.vids), _ids(a.hids))
    else: mark(a.image, a.box, a.out)


if __name__ == "__main__":
    main()
