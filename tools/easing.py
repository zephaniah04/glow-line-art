"""easing.py — easing library + curve fitting.

Each ease maps normalised time t in [0, 1] to normalised progress p (0 -> 1, may overshoot).
Names follow GSAP so a fit can be pasted straight into a timeline: `power3.out`, `expo.inOut`, `back.out(1.7)`.
A free cubic-bezier fit (CSS / After Effects / Lottie handles) is always reported alongside, because most real reels
are made in After Effects and use custom curves, not named eases.

    python3 tools/easing.py --check          # sanity values against the published definitions
"""
import math, sys

import numpy as np

np.seterr(invalid="ignore", divide="ignore")  # np.where evaluates both branches; masked values are discarded


def _in(n):  return lambda t: t ** n
def _out(n): return lambda t: 1 - (1 - t) ** n
def _inout(n): return lambda t: np.where(t < .5, 0.5 * (2 * t) ** n, 1 - 0.5 * (2 * (1 - t)) ** n)


def _expo_in(t):  return np.where(t <= 0, 0.0, 2.0 ** (10 * t - 10))
def _expo_out(t): return np.where(t >= 1, 1.0, 1 - 2.0 ** (-10 * t))
def _expo_inout(t): return np.where(t < .5, 0.5 * _expo_in(2 * t), 1 - 0.5 * _expo_in(2 * (1 - t)))


def back(overshoot):
    c1 = overshoot; c3 = c1 + 1
    fin = lambda t: c3 * t ** 3 - c1 * t ** 2
    fout = lambda t: 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
    c2 = c1 * 1.525
    finout = lambda t: np.where(t < .5, ((2 * t) ** 2 * ((c2 + 1) * 2 * t - c2)) / 2,
                                ((2 * t - 2) ** 2 * ((c2 + 1) * (2 * t - 2) + c2) + 2) / 2)
    return fin, fout, finout


def elastic_out(amp=1.0, period=0.3):
    """GSAP elastic.out(amp, period)."""
    s = period / (2 * math.pi) * math.asin(1 / amp)
    return lambda t: np.where((t <= 0) | (t >= 1), np.clip(t, 0, 1), amp * 2.0 ** (-10 * t) * np.sin((t - s) * 2 * math.pi / period) + 1)


def bounce_out(t):
    n1, d1 = 7.5625, 2.75
    return np.where(t < 1 / d1, n1 * t * t,
           np.where(t < 2 / d1, n1 * (t - 1.5 / d1) ** 2 + .75,
           np.where(t < 2.5 / d1, n1 * (t - 2.25 / d1) ** 2 + .9375, n1 * (t - 2.625 / d1) ** 2 + .984375)))


def bezier(x1, y1, x2, y2):
    """CSS cubic-bezier(x1,y1,x2,y2): solve x(s)=t for s by bisection, return y(s)."""
    def f(t):
        t = np.asarray(t, float)
        lo, hi = np.zeros_like(t), np.ones_like(t)
        for _ in range(40):
            s = (lo + hi) / 2
            x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3
            go_hi = x > t
            hi = np.where(go_hi, s, hi); lo = np.where(go_hi, lo, s)
        s = (lo + hi) / 2
        return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3
    return f


def library():
    """name -> callable. GSAP-style names, plus well-known design-system curves."""
    L = {"none (linear)": lambda t: np.asarray(t, float)}
    for n, name in ((2, "power1"), (3, "power2"), (4, "power3"), (5, "power4")):
        L[f"{name}.in"] = _in(n); L[f"{name}.out"] = _out(n); L[f"{name}.inOut"] = _inout(n)
    L["sine.in"] = lambda t: 1 - np.cos(t * math.pi / 2)
    L["sine.out"] = lambda t: np.sin(t * math.pi / 2)
    L["sine.inOut"] = lambda t: -(np.cos(math.pi * t) - 1) / 2
    L["expo.in"], L["expo.out"], L["expo.inOut"] = _expo_in, _expo_out, _expo_inout
    L["circ.in"] = lambda t: 1 - np.sqrt(1 - t ** 2)
    L["circ.out"] = lambda t: np.sqrt(1 - (t - 1) ** 2)
    L["circ.inOut"] = lambda t: np.where(t < .5, (1 - np.sqrt(1 - (2 * t) ** 2)) / 2, (np.sqrt(1 - (-2 * t + 2) ** 2) + 1) / 2)
    for ov in (1.0, 1.4, 1.7, 2.2, 3.0):
        fi, fo, fio = back(ov * 1.0)
        tag = f"({ov:g})"
        L[f"back.in{tag}"], L[f"back.out{tag}"], L[f"back.inOut{tag}"] = fi, fo, fio
    for amp, per in ((1.0, 0.3), (1.0, 0.5), (1.2, 0.4)):
        L[f"elastic.out({amp:g},{per:g})"] = elastic_out(amp, per)
    L["bounce.out"] = bounce_out
    css = {"css ease": (.25, .1, .25, 1), "css ease-in": (.42, 0, 1, 1), "css ease-out": (0, 0, .58, 1), "css ease-in-out": (.42, 0, .58, 1),
           "easeOutQuint (.22,1,.36,1)": (.22, 1, .36, 1), "easeOutExpo (.16,1,.3,1)": (.16, 1, .3, 1),
           "easeInOutCubic (.65,0,.35,1)": (.65, 0, .35, 1), "easeOutBack (.34,1.56,.64,1)": (.34, 1.56, .64, 1),
           "material standard (.4,0,.2,1)": (.4, 0, .2, 1), "iOS-ish (.32,.72,0,1)": (.32, .72, 0, 1)}
    for k, v in css.items():
        L[k] = bezier(*v)
    return L


# ───────────────────────────── fitting ─────────────────────────────
def _plateaus(values, times):
    """Normalise a measured channel to progress p (0 -> 1) using its resting values before and after the move.
    Returns None when there is no usable start/end rest (the range cut the motion off) or the channel is flat."""
    v = np.asarray(values, float); t = np.asarray(times, float)
    if len(v) < 6:
        return None
    k = max(2, len(v) // 12)
    v0 = float(np.median(v[:k])); v1 = float(np.median(v[-k:]))
    span = v1 - v0
    if abs(span) < 1e-9:
        return None
    return t, (v - v0) / span, v0, v1, span


def _model(fn, t, t0, d):
    u = np.clip((t - t0) / max(d, 1e-4), 0.0, 1.0)
    with np.errstate(all="ignore"):
        return np.asarray(fn(u), float)


def _window(p, pad=3):
    out = np.where(np.abs(p - 1) > 0.01)[0]
    inn = np.where(p > 0.01)[0]
    if not len(inn) or not len(out):
        return None
    i0 = max(int(inn[0]) - pad, 0); i1 = min(int(out[-1]) + pad + 1, len(p))
    return (i0, i1) if i1 - i0 >= 4 else None


def fit(values, times, top=3):
    """Rank named eases + a free cubic-bezier against a measured channel.

    Joint fit of (start time, duration) for every ease against the whole series, so the answer does not depend on
    where we think the motion ends (ease-out tails take 40% of the time to cover the last 3% of the travel).
    RMSE is in units of total travel: < 0.03 good, 0.03-0.06 plausible, > 0.06 poor (try bezier / spring / multi-stage).
    Needs a resting plateau before AND after the move inside the range."""
    pl = _plateaus(values, times)
    if pl is None:
        return None
    t, p, v0, v1, span = pl
    w = _window(p)
    if w is None:
        return None
    i0, i1 = w
    tw, pw = t[i0:i1], p[i0:i1]
    dt = float(np.median(np.diff(t)))
    rising = np.where(p > 0.01)[0][0]
    t0g = float(t[max(rising - 1, 0)]); unsettled = np.where(np.abs(p - 1) > 0.02)[0]
    t1g = float(t[min(unsettled[-1] + 1, len(t) - 1)])
    d0 = max(t1g - t0g, 2 * dt)
    from scipy.optimize import minimize

    def solve(fn):
        best = (9.0, t0g, d0)
        for dm in (0.5, 0.65, 0.8, 1.0, 1.2, 1.5, 1.9, 2.5):
            for sh in (-3, -2, -1, 0, 1, 2, 3):
                t0 = t0g + sh * dt * 0.5; d = d0 * dm
                e = float(np.sqrt(np.mean((_model(fn, tw, t0, d) - pw) ** 2)))
                if e < best[0]:
                    best = (e, t0, d)
        r = minimize(lambda x: float(np.sqrt(np.mean((_model(fn, tw, x[0], abs(x[1])) - pw) ** 2))), [best[1], best[2]], method="Nelder-Mead",
                     options={"xatol": 1e-4, "fatol": 1e-6, "maxiter": 200})
        return (float(r.fun), float(r.x[0]), float(abs(r.x[1]))) if r.fun < best[0] else best

    scored = []
    for name, fn in library().items():
        e, t0, d = solve(fn)
        scored.append((e, name, t0, d))
    scored.sort()
    e, name, t0, d = scored[0]
    bez = fit_bezier(tw, pw, t0, d)
    peak = float(p[i0:i1].max())
    k = max(2, len(p) // 12); warn = []
    if np.ptp(p[:k]) > 0.04:
        warn.append("start rest not captured: the range begins mid-move (or tracking was lost before it began); start/duration are unreliable")
    if np.ptp(p[-k:]) > 0.04:
        warn.append("end rest not captured: the range ends mid-move; duration is unreliable")
    margin = scored[1][0] - scored[0][0] if len(scored) > 1 else 0.0
    return {"meta": {"t_start": round(t0, 4), "t_end": round(t0 + d, 4), "duration": round(d, 4), "frames": round(d / dt, 1), "travel": round(span, 5),
                     "v_start": round(v0, 5), "v_end": round(v1, 5), "overshoot": round(max(0.0, peak - 1.0), 4), "samples": int(i1 - i0), "warnings": warn},
            "ranked": [{"ease": n, "rmse": round(er, 4), "t_start": round(a, 4), "duration": round(b, 4)} for er, n, a, b in scored[:top]],
            "ambiguous": bool(margin < 0.002 + 0.1 * scored[0][0]),
            "bezier": bez,
            "progress": {"t": [round(float((x - t0) / d), 4) for x in tw], "p": [round(float(x), 4) for x in pw]}}


def fit_bezier(tw, pw, t0, d):
    """Free cubic-bezier + window, jointly. Handles are x in [0,1] (CSS rule); y may over/undershoot."""
    from scipy.optimize import minimize

    def loss(x):
        a, b, c, e, s, dd = x
        if not (0 <= a <= 1 and 0 <= c <= 1) or dd <= 1e-3:
            return 1e3
        return float(np.sqrt(np.mean((bezier(a, b, c, e)(np.clip((tw - s) / dd, 0, 1)) - pw) ** 2)))
    best = None
    for st in ((.25, .1, .25, 1), (.42, 0, .58, 1), (0, 0, .58, 1), (.16, 1, .3, 1), (.5, 0, .9, .5), (.34, 1.4, .64, 1)):
        r = minimize(loss, [*st, t0, d], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-6, "maxiter": 600})
        if best is None or r.fun < best.fun:
            best = r
    x1, y1, x2, y2, s, dd = [float(v) for v in best.x]
    return {"css": f"cubic-bezier({x1:.3f}, {y1:.3f}, {x2:.3f}, {y2:.3f})", "x1": round(x1, 3), "y1": round(y1, 3), "x2": round(x2, 3), "y2": round(y2, 3),
            "t_start": round(s, 4), "duration": round(dd, 4), "rmse": round(float(best.fun), 4)}


def check():
    """Sanity values from the published definitions (Penner / GSAP docs)."""
    L = library(); ok = True
    def want(name, t, v, tol=1e-3):
        nonlocal ok
        got = float(np.asarray(L[name](np.asarray(t, float))))
        good = abs(got - v) < tol
        ok &= good
        print(("ok   " if good else "FAIL ") + f"{name}({t}) = {got:.4f}  expected {v}")
    want("power2.out", .5, .875); want("power3.out", .5, .9375); want("power1.in", .5, .25); want("power2.inOut", .5, .5)
    want("sine.out", .5, math.sin(math.pi / 4)); want("expo.out", .5, 1 - 2 ** -5); want("circ.out", .5, math.sqrt(.75))
    want("back.out(1.7)", .5, 1 + 2.7 * (-.5) ** 3 + 1.7 * .25)
    want("bounce.out", .5, 0.765625, 1e-3); want("css ease-in-out", .5, .5)
    want("none (linear)", .3, .3)
    for n, f in L.items():
        a, b = float(np.asarray(f(np.asarray(0.0)))), float(np.asarray(f(np.asarray(1.0))))
        if abs(a) > 1e-6 or abs(b - 1) > 1e-6:
            ok = False; print(f"FAIL {n}: endpoints {a:.4f} -> {b:.4f}")
    print("easing library:", "OK" if ok else "FAILED", f"({len(L)} curves)")
    return ok


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    print(__doc__)
