#!/usr/bin/env python3
"""transitions.py — depth 3: find EVERY boundary (hard cut and soft) and say what kind of transition it is.

    python3 tools/transitions.py VIDEO --out projects/<id>/analysis/transitions [--w 96]

Why: analyze.py's detector only catches hard cuts. Reels are full of dissolves, wipes, pushes, whip/zoom-throughs and
flash cuts, and those carry most of the "edit" feel. This tool looks at every frame at native fps:

  1. two cheap per-frame signals: colour-histogram jump between neighbours, and between frames 0.2 s apart
  2. candidate boundaries (hard: sudden jump; soft: gradual change with no hard cut inside the window)
  3. per candidate, a crossfade model  F(t) = A + alpha(t)(B - A)  gives the transition's frames, duration and residual
  4. classification: hard_cut | dissolve | fade_black | fade_white | wipe_<enters_from> | push_<enters_from> |
     iris_open/close | zoom_through | unknown. Each carries a confidence and a dense PNG burst to verify by eye.

Honest limits (validated on ffmpeg xfade ground truth in tools/selftest.py):
  - the classifier reads A and B from ~0.45 s before/after the boundary; busy motion inside the shots blurs alpha
  - custom After Effects transitions (shape wipes, glitch, light leaks, motion-blur whips) often land in `unknown`:
    that is a prompt to LOOK at the burst PNG and name it yourself, then record it in ledger.json
  - names describe what the pixels did, not what the editor called the preset
"""
import argparse, os, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import probe, read_frames, dump_json
import contact_sheet


def _hist(frames):
    out = []
    for f in frames:
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        h = cv2.calcHist([hsv], [0, 1, 2], None, [12, 4, 4], [0, 180, 0, 256, 0, 256]).ravel()
        out.append(h / max(h.sum(), 1))
    return np.asarray(out)


def candidates(F, fps):
    G = np.asarray([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in F]).astype(np.float32) / 255
    H = _hist(F)
    n = len(F)
    p = np.r_[0.0, np.abs(np.diff(G, axis=0)).mean((1, 2))]
    a = np.r_[0.0, 0.5 * np.abs(np.diff(H, axis=0)).sum(1)]
    w = max(3, int(round(0.2 * fps)))
    c = np.zeros(n)
    for i in range(w, n - w):
        c[i] = 0.5 * np.abs(H[i + w] - H[i - w]).sum()
    hard = []
    for i in range(1, n):
        nb = max(p[i - 1] if i > 1 else 0, p[i + 1] if i + 1 < n else 0)
        # a CUT is an isolated one-frame jump in pixels that the colour histogram confirms; fades/wipes change every
        # frame a little (neighbours jump too) and fast-moving elements change pixels but not the palette
        if p[i] > 0.08 and p[i] > 4 * nb and a[i] > 0.10:
            if not hard or i - hard[-1] > 2:
                hard.append(i)
    # soft: contiguous REGIONS where frames 0.2 s apart differ a lot (width = transition + 2w); one candidate per region
    # at its centre (argmax inside a plateau is noise-dependent). Regions that contain a hard cut belong to the cut.
    soft = []
    on = c > 0.30; i = 0
    while i < n:
        if not on[i]:
            i += 1; continue
        s0 = i
        while i < n and (on[i] or (i + 2 < n and on[i + 1:i + 3].any())):
            i += 1
        e0 = i - 1
        while e0 > s0 and not on[e0]:
            e0 -= 1
        if not any(s0 - 1 <= h <= e0 + 1 for h in hard) and e0 - s0 >= 2:
            soft.append((s0 + e0) // 2)
    return sorted([(i, "hard") for i in hard] + [(i, "soft") for i in soft]), G, a, p, c, w


def _alpha(F, iA, iB):
    A = F[iA].astype(np.float32); B = F[iB].astype(np.float32); D = B - A
    den = float((D ** 2).sum()) + 1e-6
    al, res = [], []
    for i in range(iA, iB + 1):
        d = F[i].astype(np.float32) - A
        a = float((d * D).sum() / den)
        al.append(a); res.append(float(np.sqrt(((d - a * D) ** 2).sum() / den)))
    return np.asarray(al), np.asarray(res)


def _run(al, centre):
    """Contiguous run of frames around `centre` that are neither A (alpha<0.05) nor B (alpha>0.95); one-frame gaps allowed."""
    lo = hi = centre; gap = 0
    i = centre
    while i >= 0 and gap <= 1:
        if 0.05 < al[i] < 0.95:
            lo = i; gap = 0
        else:
            gap += 1
        i -= 1
    gap = 0; i = centre
    while i < len(al) and gap <= 1:
        if 0.05 < al[i] < 0.95:
            hi = i; gap = 0
        else:
            gap += 1
        i += 1
    return lo, hi


def _coverage_run(F, iA, iB, centre):
    """Frames where the new picture covers 3-97% of the frame (works for wipes/pushes/irises where alpha is meaningless)."""
    A = cv2.GaussianBlur(F[iA].astype(np.float32), (5, 5), 0); B = cv2.GaussianBlur(F[iB].astype(np.float32), (5, 5), 0)
    cov = []
    for i in range(iA, iB + 1):
        X = cv2.GaussianBlur(F[i].astype(np.float32), (5, 5), 0)
        cov.append(float((np.abs(X - B).mean(2) < np.abs(X - A).mean(2)).mean()))
    cov = np.asarray(cov); rel = centre - iA
    inside = (cov > 0.03) & (cov < 0.97)
    if not inside.any():
        return None
    lo = hi = int(np.argmin(np.abs(np.where(inside)[0] - rel))); idx = np.where(inside)[0]; lo = hi = idx[lo]
    while lo - 1 >= 0 and inside[lo - 1]: lo -= 1
    while hi + 1 < len(cov) and inside[hi + 1]: hi += 1
    return lo + iA, hi + iA, cov


def _orient(img, frm):
    """Rotate/flip so the new picture enters from the +x side (right)."""
    if frm in ("top", "bottom"):
        img = np.swapaxes(img, 0, 1)
    if frm in ("left", "top"):
        img = img[:, ::-1]
    return img


def _motion_model(Xg, Ag, Bg, frm, own_B):
    """Which of wipe / push / cover / uncover explains the middle frame? Residuals of four hypotheses on the two sides
    of the seam. Returns (name, residual)."""
    X, A, B = (_orient(v, frm).astype(np.float32) for v in (Xg, Ag, Bg))
    own = _orient(own_B, frm)
    w = X.shape[1]; nB = int(round((own.mean(0) > 0.5).sum()))
    if nB < 3 or nB > w - 3:
        return None
    L, R = slice(0, w - nB), slice(w - nB, w)
    m = lambda u, v: float(np.abs(u - v).mean())
    hyp = {"wipe": m(X[:, L], A[:, L]) + m(X[:, R], B[:, R]),
           "push": m(X[:, L], A[:, nB:]) + m(X[:, R], B[:, :nB]),
           "cover": m(X[:, L], A[:, L]) + m(X[:, R], B[:, :nB]),
           "uncover": m(X[:, L], A[:, nB:]) + m(X[:, R], B[:, R])}
    name = min(hyp, key=hyp.get)
    return name, hyp[name] / 2 / 255, hyp


def classify(F, G, iA, iB, centre, fps, kind_hint):
    if kind_hint == "hard":
        flash = bool(max(G[max(centre - 1, 0)].mean(), G[centre].mean()) > 0.9 and min(G[max(centre - 1, 0)].mean(), G[centre].mean()) < 0.8)
        return {"kind": "flash_cut" if flash else "hard_cut", "frames": 0, "i_start": centre, "i_end": centre, "confidence": 0.9, "alpha_curve": [], "residual_mid": None}
    lumall = np.asarray([G[i].mean() for i in range(iA, iB + 1)]); ends = (G[iA].mean(), G[iB].mean())
    # 1. through white / black: decided on luminance alone (alpha is meaningless when the middle is a flat colour)
    for name, test in (("fade_white", lumall.max() > 0.88 and lumall.max() - max(ends) > 0.2),
                       ("fade_black", lumall.min() < 0.12 and min(ends) - lumall.min() > 0.15)):
        if test:
            sign = 1 if name == "fade_white" else -1
            pk = int(np.argmax(sign * lumall)); level = (sign * lumall[pk] + sign * (max(ends) if sign > 0 else min(ends))) / 2
            lo = hi = pk
            while lo - 1 >= 0 and sign * lumall[lo - 1] > level: lo -= 1
            while hi + 1 < len(lumall) and sign * lumall[hi + 1] > level: hi += 1
            return {"kind": name, "frames": int(hi - lo + 1), "i_start": iA + lo, "i_end": iA + hi, "confidence": 0.85, "alpha_curve": [], "residual_mid": None,
                    "peak_luma": round(float(lumall[pk]), 3)}
    al, res = _alpha(F, iA, iB); off = iA
    rel = int(np.argmin(np.abs(np.arange(iA, iB + 1) - centre)))
    lo, hi = _run(al, rel)
    L = hi - lo + 1 if 0.05 < al[lo] < 0.95 else 0
    if L <= 1:
        return {"kind": "hard_cut", "frames": 0, "i_start": off + rel, "i_end": off + rel, "confidence": 0.55, "alpha_curve": [], "residual_mid": None}
    mid_rel = lo + int(np.argmin(np.abs(al[lo:hi + 1] - 0.5))); mid = off + mid_rel
    out = {"frames": int(L), "i_start": int(lo + off), "i_end": int(hi + off), "alpha_curve": [round(float(x), 3) for x in al[lo:hi + 1]],
           "residual_mid": round(float(res[mid_rel]), 3)}
    # 2. crossfade-shaped
    if res[mid_rel] < 0.30:
        return {**out, "kind": "dissolve", "confidence": round(float(0.9 - res[mid_rel]), 2)}
    # 3. spatial: who owns each pixel in the middle frame? (coverage also gives the true start/end)
    cr = _coverage_run(F, iA, iB, centre)
    Fm = cv2.GaussianBlur(F[mid].astype(np.float32), (5, 5), 0)
    dA = np.abs(Fm - cv2.GaussianBlur(F[iA].astype(np.float32), (5, 5), 0)).mean(2)
    dB = np.abs(Fm - cv2.GaussianBlur(F[iB].astype(np.float32), (5, 5), 0)).mean(2)
    M = (dB < dA).astype(np.float32); h, w = M.shape
    px, py = M.mean(0), M.mean(1)
    cx = np.corrcoef(px, np.arange(w))[0, 1] if px.std() > 1e-3 else 0.0
    cy = np.corrcoef(py, np.arange(h))[0, 1] if py.std() > 1e-3 else 0.0
    yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    inner, outer = M[r < 0.15].mean(), M[r > 0.4].mean()
    def span(kind_, conf, **kw):
        o = {**out, "kind": kind_, "confidence": conf, **kw}
        if cr:
            o.update({"i_start": int(cr[0]), "i_end": int(cr[1]), "frames": int(cr[1] - cr[0] + 1)})
        return o
    if abs(inner - outer) > 0.6 and abs(cx) < 0.7 and abs(cy) < 0.7:
        return span("iris_open" if inner > outer else "iris_close", 0.7)
    if max(abs(cx), abs(cy)) > 0.75:
        horiz = abs(cx) >= abs(cy)
        frm = ("right" if cx > 0 else "left") if horiz else ("bottom" if cy > 0 else "top")
        mm = _motion_model(G[mid], G[iA], G[iB], frm, M)
        if mm and mm[1] < 0.08:
            name, resid, _ = mm
            return span({"wipe": "wipe", "push": "push", "cover": "slide_over", "uncover": "slide_off"}[name] + f"_from_{frm}", 0.8 if resid < 0.04 else 0.6,
                        seam_residual=round(float(resid), 3))
        fallback = (f"wipe_or_push_from_{frm}", 0.4)   # no seam model fits: try zoom before settling for this
    else:
        fallback = None
    # 4. zoom through: consistent radial flow between consecutive frames of the transition
    zs = []
    for i in range(max(iA, centre - 4), min(iB, centre + 4)):
        fl = cv2.calcOpticalFlowFarneback(G8(F[i]), G8(F[i + 1]), None, .5, 3, 9, 3, 5, 1.2, 0)
        yy2, xx2 = np.mgrid[0:fl.shape[0], 0:fl.shape[1]]; xc, yc = xx2 - fl.shape[1] / 2, yy2 - fl.shape[0] / 2
        zs.append(float(np.median((fl[..., 0] * xc + fl[..., 1] * yc) / (xc ** 2 + yc ** 2 + 1e-6))))
    zs = np.asarray(zs)
    if len(zs) and abs(np.median(zs)) > 0.01 and (np.sign(zs) == np.sign(np.median(zs))).mean() > 0.6:
        return {**out, "kind": "zoom_through" + ("_in" if np.median(zs) > 0 else "_out"), "confidence": 0.6, "zoom_rate_per_frame": round(float(np.median(zs)), 4)}
    if fallback:
        return span(fallback[0], fallback[1], note="spatial change but no wipe/push/slide model fits: look at the burst PNG")
    return {**out, "kind": "unknown", "confidence": 0.2, "note": "look at the burst PNG and name it; record in ledger.json"}


def G8(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)


def analyze(video, out_dir=None, width=96, bursts=True):
    info = probe(video); fps = info["fps"] or 30
    F, ts = read_frames(video, width=width)
    if len(F) < 10:
        return {"boundaries": [], "fps": fps}
    cand, G, a, p, c, w = candidates(F, fps)
    r = int(round(0.45 * fps)); rows = []
    for k, (i, hint) in enumerate(cand):
        prev_i = cand[k - 1][0] if k else 0; next_i = cand[k + 1][0] if k + 1 < len(cand) else len(F) - 1
        if hint == "hard":
            iA, iB = max(i - 1, 0), min(i, len(F) - 1)
        else:
            rl = max(3, min(r, (i - prev_i) // 2)); rr = max(3, min(r, (next_i - i) // 2))
            iA, iB = max(i - rl, 0), min(i + rr, len(F) - 1)
        res = classify(F, G, iA, iB, i, fps, hint)
        t0 = ts[res["i_start"]]; t1 = ts[res["i_end"]] + (1 / fps if res["frames"] else 0)
        row = {"id": k + 1, "kind": res["kind"], "t_start": round(float(t0), 3), "t_end": round(float(t1), 3), "t_centre": round(float((t0 + t1) / 2), 3),
               "frames": res["frames"], "duration_s": round(float(t1 - t0), 3), "confidence": res["confidence"],
               "hist_jump": round(float(a[i]), 3), **{k2: v for k2, v in res.items() if k2 not in ("kind", "frames", "i_start", "i_end", "confidence")}}
        rows.append(row)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        if bursts:
            for row in rows:
                pad = 0.12
                a0 = max(0.0, row["t_start"] - pad); b0 = min(info["duration"], row["t_end"] + pad + 1 / fps)
                row["burst"] = os.path.relpath(contact_sheet.burst(video, f"{a0:.3f}:{b0:.3f}", os.path.join(out_dir, f"t{row['id']:02d}_{row['kind']}_{row['t_centre']:.2f}s.png"), cols=min(12, max(4, int(round((b0 - a0) * fps)))), w=150), out_dir)
        shots = _shots(rows, info["duration"])
        dump_json({"video": video, "fps": fps, "boundaries": rows, "shots_incl_soft": shots}, os.path.join(out_dir, "transitions.json"))
    return {"boundaries": rows, "fps": fps}


def _shots(rows, dur):
    edges = [0.0] + [r["t_centre"] for r in rows] + [dur]
    return [{"shot": i + 1, "start": round(a, 3), "end": round(b, 3), "duration": round(b - a, 3)} for i, (a, b) in enumerate(zip(edges, edges[1:]))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--out"); ap.add_argument("--w", type=int, default=96); ap.add_argument("--no-bursts", action="store_true")
    a = ap.parse_args()
    res = analyze(a.video, a.out, a.w, bursts=not a.no_bursts)
    print(f"{len(res['boundaries'])} boundaries @ {res['fps']} fps")
    for b in res["boundaries"]:
        print(f"  #{b['id']:2d} {b['kind']:18s} {b['t_start']:6.2f}-{b['t_end']:6.2f}s  {b['frames']:2d} fr  conf {b['confidence']}")
    if a.out:
        print("wrote", os.path.join(a.out, "transitions.json"))


if __name__ == "__main__":
    main()
