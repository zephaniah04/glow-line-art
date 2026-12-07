#!/usr/bin/env python3
"""motion_trace.py — depth 4: how does ONE element move? (trajectory, scale, opacity/colour, and the easing behind it)

    # 1. find where things move (numbered boxes on a heat map)
    python3 tools/motion_trace.py suggest  VIDEO --range 0.8:3.0 --out OUTDIR
    # 2. follow an element from its REST frame (the frame after it has settled), forwards and backwards in time
    python3 tools/motion_trace.py track    VIDEO --at 2.9 --bbox x,y,w,h --range 0.5:3.0 --out OUTDIR --name hero
    # 3. an element that fades / changes colour in place: measure the ROI instead of following it
    python3 tools/motion_trace.py prop     VIDEO --bbox x,y,w,h --range 0.5:2.0 --out OUTDIR --name title
    # 4. an element that grows from nothing / flies in from off-screen / has no texture: measure its silhouette
    #    against a clean background frame (bbox = a generous region where it lives; --bg-at = a time it is absent)
    python3 tools/motion_trace.py silhouette VIDEO --bbox x,y,w,h --bg-at 0.0 --range 0.0:2.0 --out OUTDIR --name badge

bbox is in ORIGINAL video pixels (x,y = top-left). Use tools/locate.py to get it without guessing coordinates.

Outputs (OUTDIR/<name>.*): .json (series + fits), _curve.png (measured progress vs best ease), _path.png (onion skin).

What the fit means: progress p(t) is normalised to the element's own start -> end, so the result is a *shape*
(ease name + cubic-bezier + duration + travel + overshoot). RMSE is in units of total travel; < 0.03 is a good match.
Limits you must respect:
  - track follows pixels, not meaning. If the element changes appearance while moving (text typing, morph) the
    match score drops; frames below --min-score are discarded and reported.
  - motion blur smears position by up to half a frame of travel; at native fps this is under the noise floor for
    most reels but matters for whip transitions.
  - a clip that is itself a screen recording / re-encode of the motion keeps its timing; a frame-rate conversion
    (e.g. 24 -> 30 with blending) does not. Check report.json fps first.
"""
import argparse, os, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import probe, read_frames, tile_label, save_png, dump_json, font
import easing


def _rng(s, default):
    if not s:
        return default
    a, b = s.split(":"); return float(a), float(b)


# ───────────────────────────── suggest ─────────────────────────────
def suggest(video, rng, out, width=270, top=6):
    info = probe(video); a, b = _rng(rng, (0, info["duration"]))
    F, ts = read_frames(video, a, b, width=width, gray=True)
    if len(F) < 3:
        sys.exit("range has no frames")
    F = F.astype(np.float32)
    D = np.abs(np.diff(F, axis=0))
    D = np.stack([cv2.GaussianBlur(d, (5, 5), 0) for d in D])
    # ignore whole-frame cuts/flashes: a frame pair that changes > 35% of pixels is an edit, not an element
    keep = (D > 20).mean((1, 2)) < 0.35
    heat = D[keep].sum(0) if keep.any() else D.sum(0)
    m = (heat > max(heat.max() * 0.18, 60)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    comps = sorted(range(1, n), key=lambda i: -float(heat[lab == i].sum()))[:top]
    sx = info["width"] / F.shape[2]; sy = info["height"] / F.shape[1]
    rows = []
    vis = cv2.cvtColor(F[len(F) // 2].astype(np.uint8), cv2.COLOR_GRAY2BGR)
    hm = cv2.applyColorMap(np.clip(heat / (heat.max() + 1e-6) * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    vis = cv2.addWeighted(vis, 0.45, hm, 0.55, 0)
    for k, i in enumerate(comps, 1):
        x, y, w, h, area = stats[i]
        pad = 3
        box = [int(max(0, (x - pad) * sx)), int(max(0, (y - pad) * sy)), int(min(info["width"], (w + 2 * pad) * sx)), int(min(info["height"], (h + 2 * pad) * sy))]
        rows.append({"id": k, "bbox": box, "bbox_norm": [round(x / F.shape[2], 3), round(y / F.shape[1], 3), round(w / F.shape[2], 3), round(h / F.shape[1], 3)],
                     "activity": round(float(heat[lab == i].sum() / heat.sum()), 3)})
        cv2.rectangle(vis, (x, y), (x + w, y + h), (255, 255, 255), 1)
        cv2.putText(vis, str(k), (x + 3, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
    os.makedirs(out, exist_ok=True)
    save_png(vis, os.path.join(out, "suggest.png")); dump_json({"range": [a, b], "regions": rows}, os.path.join(out, "suggest.json"))
    for r in rows:
        print(f"#{r['id']}  bbox(original px) {r['bbox']}  share of activity {r['activity']}")
    print("wrote", os.path.join(out, "suggest.png"))


# ───────────────────────────── track ─────────────────────────────
def _match(gray, tmpl, prev, scale, search_pad, scales):
    """Best NCC position/scale near `prev` (centre, in analysis px). Returns (cx, cy, scale, score)."""
    H, W = gray.shape; th0, tw0 = tmpl.shape
    best = (-1.0, prev[0], prev[1], scale)
    for s in scales:
        sc = scale * s
        tw, th = max(8, int(round(tw0 * sc))), max(8, int(round(th0 * sc)))
        if tw >= W or th >= H:
            continue
        t = cv2.resize(tmpl, (tw, th), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
        x0 = int(max(0, prev[0] - tw / 2 - search_pad)); y0 = int(max(0, prev[1] - th / 2 - search_pad))
        x1 = int(min(W, prev[0] + tw / 2 + search_pad)); y1 = int(min(H, prev[1] + th / 2 + search_pad))
        win = gray[y0:y1, x0:x1]
        if win.shape[0] < th or win.shape[1] < tw:
            continue
        res = cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(res)
        dx = dy = 0.0
        if 0 < loc[0] < res.shape[1] - 1 and 0 < loc[1] < res.shape[0] - 1:   # parabolic sub-pixel refinement
            l, c, r = res[loc[1], loc[0] - 1], res[loc[1], loc[0]], res[loc[1], loc[0] + 1]
            u, d = res[loc[1] - 1, loc[0]], res[loc[1] + 1, loc[0]]
            dx = 0.5 * (l - r) / (l - 2 * c + r + 1e-9); dy = 0.5 * (u - d) / (u - 2 * c + d + 1e-9)
        if mx > best[0]:
            best = (float(mx), x0 + loc[0] + dx + tw / 2, y0 + loc[1] + dy + th / 2, sc)
    return best[1], best[2], best[3], best[0]


def track(video, at, bbox, rng, out, name, width=540, min_score=0.75):
    info = probe(video); a, b = _rng(rng, (0, info["duration"]))
    F, ts = read_frames(video, a, b, width=width, gray=True)
    if len(F) < 4:
        sys.exit("range has no frames")
    sx = F.shape[2] / info["width"]
    x, y, w, h = [v * sx for v in bbox]
    k0 = int(np.argmin(np.abs(np.asarray(ts) - at)))
    g = F.astype(np.float32)
    tmpl = g[k0][int(y):int(y + h), int(x):int(x + w)]
    if tmpl.size == 0 or tmpl.std() < 2.0:
        sys.exit("template is flat (std < 2): pick a bbox with texture/edges, or use `prop` for flat shapes")
    n = len(F)
    cx = np.full(n, np.nan); cy = np.full(n, np.nan); sc = np.full(n, np.nan); score = np.zeros(n)
    cx[k0], cy[k0], sc[k0], score[k0] = x + w / 2, y + h / 2, 1.0, 1.0
    coarse = [0.7, 0.8, 0.9, 0.95, 1.0, 1.05, 1.1, 1.25, 1.4]
    for order in (range(k0 + 1, n), range(k0 - 1, -1, -1)):
        prev, ps, lost = (cx[k0], cy[k0]), 1.0, 0
        for k in order:
            pad = max(w, h) * 1.2 + 24
            px, py, s, m = _match(g[k], tmpl, prev, ps, pad, coarse if lost else [0.9, 0.95, 0.98, 1.0, 1.02, 1.05, 1.1])
            if m >= min_score:
                cx[k], cy[k], sc[k], score[k] = px, py, s, m
                prev, ps, lost = (px, py), s, 0
            else:
                lost += 1; score[k] = m
                if lost > 6:
                    break
    ok = ~np.isnan(cx)
    t = np.asarray(ts)
    W0, H0 = info["width"], info["height"]
    chans = {"x": cx / sx / W0, "y": cy / sx / H0, "scale": sc}
    fits = {}
    for nm, arr in chans.items():
        arr_ok, t_ok = arr[ok], t[ok]
        span = np.nanmax(arr_ok) - np.nanmin(arr_ok) if ok.any() else 0
        floor = {"x": 0.012, "y": 0.012, "scale": 0.04}[nm]
        if span < floor:
            fits[nm] = {"moved": False, "travel": round(float(span), 4)}
            continue
        # fit the longest contiguous tracked run that contains the motion
        f = easing.fit(arr_ok, t_ok)
        fits[nm] = {"moved": True, **(f or {"error": "could not isolate a start/end (motion cut off by the range, or never settles)"})}
    res = {"video": video, "at": at, "bbox": bbox, "range": [a, b], "fps": info["fps"], "frames_total": int(n), "frames_tracked": int(ok.sum()),
           "frames_lost": int((~ok).sum()), "min_score": min_score,
           "series": {"t": [round(float(v), 4) for v in t], "x": _r(chans["x"]), "y": _r(chans["y"]), "scale": _r(chans["scale"]), "score": _r(score)},
           "fits": fits}
    os.makedirs(out, exist_ok=True)
    dump_json(res, os.path.join(out, f"{name}.json"))
    _plot(fits, os.path.join(out, f"{name}_curve.png"), name)
    _onion(F, ts, cx, cy, w, h, sc, os.path.join(out, f"{name}_path.png"), video, info)
    _print(name, fits, int(ok.sum()), n, info["fps"])
    return res


def _r(a):
    return [None if np.isnan(v) else round(float(v), 5) for v in a]


# ───────────────────────────── prop ─────────────────────────────
def prop(video, bbox, rng, out, name, width=540):
    info = probe(video); a, b = _rng(rng, (0, info["duration"]))
    F, ts = read_frames(video, a, b, width=width)
    sx = F.shape[2] / info["width"]
    x, y, w, h = [int(v * sx) for v in bbox]
    roi = F[:, y:y + h, x:x + w].astype(np.float32)
    luma = (0.114 * roi[..., 0] + 0.587 * roi[..., 1] + 0.299 * roi[..., 2]).mean((1, 2)) / 255
    B, G, R = [roi[..., i].mean((1, 2)) / 255 for i in range(3)]
    hsv = np.stack([cv2.cvtColor(r.astype(np.uint8), cv2.COLOR_BGR2HSV)[..., 1].mean() / 255 for r in roi])
    chans = {"luma": luma, "red": R, "green": G, "blue": B, "saturation": hsv}
    fits = {}; best = None
    for nm, arr in chans.items():
        span = float(arr.max() - arr.min())
        if span < 0.03:
            fits[nm] = {"moved": False, "travel": round(span, 4)}; continue
        f = easing.fit(arr, ts)
        fits[nm] = {"moved": True, **(f or {"error": "no clean start/end"})}
        if best is None or span > best[0]:
            best = (span, nm)
    res = {"video": video, "bbox": bbox, "range": [a, b], "primary_channel": best and best[1], "fits": fits,
           "series": {"t": [round(float(v), 4) for v in ts], **{k: _r(v) for k, v in chans.items()}}}
    os.makedirs(out, exist_ok=True)
    dump_json(res, os.path.join(out, f"{name}.json"))
    _plot(fits, os.path.join(out, f"{name}_curve.png"), name)
    _print(name, fits, len(ts), len(ts), info["fps"])
    return res


# ───────────────────────────── silhouette ─────────────────────────────
def silhouette(video, bbox, rng, out, name, bg_at=None, thr=28, width=540):
    """Per-frame bounding box of everything in the ROI that differs from a clean background frame. Needs no texture and
    works for elements that grow from nothing or enter from off-screen. Edges clipped by the frame/ROI border are
    flagged: a clipped edge says where the frame ends, not where the element is."""
    info = probe(video); a, b = _rng(rng, (0, info["duration"]))
    F, ts = read_frames(video, a, b, width=width)
    sx = F.shape[2] / info["width"]
    x, y, w, h = [int(round(v * sx)) for v in bbox]
    x, y = max(x, 0), max(y, 0); w = min(w, F.shape[2] - x); h = min(h, F.shape[1] - y)
    if bg_at is None:
        bgf = F[0]
    else:
        B, _ = read_frames(video, max(bg_at, 0), max(bg_at, 0) + 1.5 / (info["fps"] or 30), width=width)
        bgf = B[0]
    bgr = bgf[y:y + h, x:x + w].astype(np.int16)
    n = len(F); cols = {k: np.full(n, np.nan) for k in ("x0", "x1", "y0", "y1", "area")}; clipped = np.zeros(n, bool)
    for i in range(n):
        d = np.abs(F[i][y:y + h, x:x + w].astype(np.int16) - bgr).max(axis=2).astype(np.uint8)
        m = (cv2.GaussianBlur(d, (3, 3), 0) > thr).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        ys, xs = np.where(m)
        if len(xs) < 20:
            continue
        cols["x0"][i], cols["x1"][i], cols["y0"][i], cols["y1"][i] = xs.min() + x, xs.max() + x + 1, ys.min() + y, ys.max() + y + 1
        cols["area"][i] = float(len(xs))
        clipped[i] = xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1
    Wn, Hn = F.shape[2], F.shape[1]
    chans = {"cx": (cols["x0"] + cols["x1"]) / 2 / Wn, "cy": (cols["y0"] + cols["y1"]) / 2 / Hn,
             "width": (cols["x1"] - cols["x0"]) / Wn, "height": (cols["y1"] - cols["y0"]) / Hn, "size": np.sqrt(cols["area"] / (Wn * Hn))}
    floors = {"cx": 0.012, "cy": 0.012, "width": 0.03, "height": 0.03, "size": 0.03}
    fits = {}
    for nm, arr in chans.items():
        ok = ~np.isnan(arr)
        if ok.sum() < 6 or (np.nanmax(arr) - np.nanmin(arr)) < floors[nm]:
            fits[nm] = {"moved": False, "travel": round(float(np.nanmax(arr) - np.nanmin(arr)) if ok.any() else 0.0, 4)}; continue
        # before the element exists the channel is NaN: treat 'absent' as the start plateau of 0 for size channels
        arr2 = np.where(np.isnan(arr), 0.0, arr) if nm in ("width", "height", "size") else arr
        use = np.ones(n, bool) if nm in ("width", "height", "size") else ok
        f = easing.fit(arr2[use], np.asarray(ts)[use])
        fits[nm] = {"moved": True, **(f or {"error": "no rest plateau before and after the move inside --range"})}
    res = {"video": video, "bbox": bbox, "bg_at": bg_at, "range": [a, b], "fps": info["fps"], "clipped_frames": int(clipped.sum()),
           "series": {"t": [round(float(v), 4) for v in ts], **{k: _r(v) for k, v in chans.items()}}, "fits": fits}
    os.makedirs(out, exist_ok=True)
    dump_json(res, os.path.join(out, f"{name}.json")); _plot(fits, os.path.join(out, f"{name}_curve.png"), name)
    _print(name, fits, int((~np.isnan(chans['cx'])).sum()), n, info["fps"])
    if clipped.any():
        print(f"  note: silhouette touched the ROI/frame border in {int(clipped.sum())} frames: enlarge --bbox or read edges as clipped")
    return res


# ───────────────────────────── output ─────────────────────────────
def _print(name, fits, tracked, total, fps):
    print(f"[{name}] tracked {tracked}/{total} frames @ {fps} fps")
    for ch, f in fits.items():
        if not f.get("moved"):
            print(f"  {ch:10s} static (travel {f['travel']})"); continue
        if "ranked" not in f:
            print(f"  {ch:10s} moved, but {f.get('error')}"); continue
        m = f["meta"]
        top = ", ".join(f"{r['ease']} ({r['rmse']})" for r in f["ranked"])
        print(f"  {ch:10s} {m['duration']:.3f}s = {m['frames']:.1f} frames  t={m['t_start']:.3f}->{m['t_end']:.3f}  travel {m['travel']:+.3f}  overshoot {m['overshoot']:.1%}")
        print(f"             best: {top}" + ("   [AMBIGUOUS: top candidates are within noise of each other]" if f.get("ambiguous") else ""))
        print(f"             free fit: {f['bezier']['css']} over {f['bezier']['duration']:.3f}s (rmse {f['bezier']['rmse']})")
        for w_ in m.get("warnings", []):
            print(f"             WARNING: {w_}")


def _plot(fits, path, title):
    from PIL import Image, ImageDraw
    items = [(k, v) for k, v in fits.items() if v.get("ranked")]
    if not items:
        return
    cw, ch = 360, 300; im = Image.new("RGB", (cw * len(items), ch), (24, 24, 28)); d = ImageDraw.Draw(im); f = font(12)
    lib = easing.library()
    for i, (k, v) in enumerate(items):
        ox = i * cw; L, T, Wd, Ht = ox + 36, 30, cw - 56, ch - 70
        d.rectangle([L, T, L + Wd, T + Ht], outline=(70, 70, 80))
        d.text((ox + 8, 6), f"{title}.{k}", fill=(255, 220, 120), font=f)
        pr = v["progress"]; tn = np.asarray(pr["t"]); pn = np.asarray(pr["p"])
        lo, hi = min(-0.05, pn.min() - 0.05), max(1.05, pn.max() + 0.05)
        X = lambda t: L + Wd * t; Y = lambda p: T + Ht * (1 - (p - lo) / (hi - lo))
        d.line([(L, Y(0)), (L + Wd, Y(0))], fill=(60, 60, 70)); d.line([(L, Y(1)), (L + Wd, Y(1))], fill=(60, 60, 70))
        tt = np.linspace(0, 1, 100)
        with np.errstate(all="ignore"):
            q = np.asarray(lib[v["ranked"][0]["ease"]](tt), float)
        d.line([(X(a), Y(b)) for a, b in zip(tt, q)], fill=(90, 220, 140), width=2)
        for a, b in zip(tn, pn):
            d.ellipse([X(a) - 3, Y(b) - 3, X(a) + 3, Y(b) + 3], outline=(255, 120, 120))
        d.text((L, T + Ht + 8), f"{v['ranked'][0]['ease']}  rmse {v['ranked'][0]['rmse']}", fill=(90, 220, 140), font=f)
        d.text((L, T + Ht + 26), f"{v['bezier']['css']}", fill=(150, 170, 255), font=f)
        d.text((L, T + Ht + 44), f"{v['meta']['duration']:.3f}s  overshoot {v['meta']['overshoot']:.0%}   o = measured", fill=(190, 190, 190), font=f)
    im.save(path)


def _onion(F, ts, cx, cy, w, h, sc, path, video, info):
    """Onion skin: ghosts of the element at evenly spaced tracked frames (so spacing = speed) plus the path."""
    ok = np.where(~np.isnan(cx))[0]
    if len(ok) < 3:
        return
    H, W = F.shape[1:3]
    base = (cv2.cvtColor(F[ok[0]], cv2.COLOR_GRAY2BGR).astype(np.float32) * 0.5)
    step = max(1, len(ok) // 12)
    for j in ok[::step]:
        bw, bh = w * sc[j], h * sc[j]
        x0, y0 = int(max(0, cx[j] - bw / 2)), int(max(0, cy[j] - bh / 2)); x1, y1 = int(min(W, cx[j] + bw / 2)), int(min(H, cy[j] + bh / 2))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        ghost = cv2.cvtColor(F[j][y0:y1, x0:x1], cv2.COLOR_GRAY2BGR).astype(np.float32)
        base[y0:y1, x0:x1] = np.maximum(base[y0:y1, x0:x1], ghost * 0.8)
        cv2.rectangle(base, (x0, y0), (x1, y1), (90, 220, 255), 1)
    pts = np.array([[cx[j], cy[j]] for j in ok], np.int32)
    cv2.polylines(base, [pts], False, (60, 255, 255), 1, cv2.LINE_AA)
    for j in ok:
        cv2.circle(base, (int(cx[j]), int(cy[j])), 2, (0, 140, 255), -1)
    out = tile_label(np.clip(base, 0, 255).astype(np.uint8), f"path: {len(ok)} frames, {ts[ok[0]]:.2f}s -> {ts[ok[-1]]:.2f}s  (dots = frames; tight dots = slow)", size=14)
    save_png(out, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("suggest", "track", "prop", "silhouette"):
        p = sub.add_parser(c); p.add_argument("video"); p.add_argument("--range"); p.add_argument("--out", required=True)
        if c != "suggest":
            p.add_argument("--bbox", required=True, help="x,y,w,h in original video pixels"); p.add_argument("--name", default="element")
        if c == "silhouette":
            p.add_argument("--bg-at", type=float, default=None, help="time of a frame where the element is absent (default: first frame of --range)")
            p.add_argument("--thr", type=int, default=28)
        if c == "track":
            p.add_argument("--at", type=float, required=True, help="time of a REST frame where the element is fully visible and still")
            p.add_argument("--min-score", type=float, default=0.75); p.add_argument("--width", type=int, default=540)
    a = ap.parse_args()
    if a.cmd == "suggest":
        suggest(a.video, a.range, a.out)
    else:
        bbox = [float(v) for v in a.bbox.split(",")]
        if a.cmd == "track":
            track(a.video, a.at, bbox, a.range, a.out, a.name, a.width, a.min_score)
        elif a.cmd == "silhouette":
            silhouette(a.video, bbox, a.range, a.out, a.name, a.bg_at, a.thr)
        else:
            prop(a.video, bbox, a.range, a.out, a.name)


if __name__ == "__main__":
    main()
