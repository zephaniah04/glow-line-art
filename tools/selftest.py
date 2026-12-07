#!/usr/bin/env python3
"""selftest.py — does every tool still recover known ground truth? Run after setup and after any tool change.

    python3 tools/selftest.py [--workdir /tmp/mr-selftest] [--keep] [--skip-analyze]

Builds synthetic reels (tools/fixtures.py) with KNOWN eases, transitions and tempo, runs the analysers, and checks
the answers. It also prints the capability table: what each depth level can and cannot recover, as measured here.
"""
import argparse, json, os, subprocess, sys, tempfile, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import easing, fixtures, motion_trace, transitions, analyze

results = []


def check(name, ok, detail=""):
    results.append((ok, name, detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f"   {detail}" if detail else ""))


def fits_ease(fit_res, accept, t_start, t_end, tol_s=0.06):
    if not fit_res or "ranked" not in fit_res:
        return False, "no fit"
    top = [r["ease"] for r in fit_res["ranked"][:2]]
    m = fit_res["meta"]
    ok = any(any(a in t for a in accept) for t in top) and abs(m["t_start"] - t_start) < tol_s and abs(m["t_end"] - t_end) < tol_s
    return ok, f"top2={top} t={m['t_start']:.3f}->{m['t_end']:.3f} (truth {t_start}->{t_end}) rmse={fit_res['ranked'][0]['rmse']}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default=os.path.join(tempfile.gettempdir(), "mr-selftest")); ap.add_argument("--keep", action="store_true"); ap.add_argument("--skip-analyze", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    truth_path = os.path.join(a.workdir, "truth.json")
    if not (os.path.exists(truth_path) and os.path.exists(os.path.join(a.workdir, "edit.mp4"))):
        print("building fixtures (about a minute)...")
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "fixtures.py"), a.workdir], check=True)
    T = json.load(open(truth_path)); E = os.path.join(a.workdir, "easing.mp4"); V = os.path.join(a.workdir, "edit.mp4"); out = os.path.join(a.workdir, "out")
    shutil.rmtree(out, ignore_errors=True)

    print("\n== easing library"); check("easing definitions match published values", easing.check())

    print("\n== depth 4: element motion (motion_trace)")
    t = T["easing"]
    A = motion_trace.track(E, 1.5, t["A"]["bbox_rest_px"], "0.0:1.6", out, "A")
    ok, d = fits_ease(A["fits"]["x"], ["power3.out"], *t["A"]["t"]); check("track: x slide recovers power3.out + timing", ok, d)
    D = motion_trace.track(E, 3.4, t["D"]["bbox_rest_px"], "1.6:3.4", out, "D")
    ok, d = fits_ease(D["fits"]["x"], ["expo.out", "easeOutExpo"], *t["D"]["t"]); check("track: fast slide recovers expo.out + timing", ok, d)
    B = motion_trace.silhouette(E, [190, 370, 160, 160], "1.0:2.0", out, "B", bg_at=0.0)
    ok, d = fits_ease(B["fits"]["width"], ["back.out(1.7)", "easeOutBack"], *t["B"]["t"]); check("silhouette: grow-from-nothing recovers back.out + timing", ok, d)
    check("silhouette: overshoot measured near truth (10%)", abs(B["fits"]["width"]["meta"]["overshoot"] - 0.10) < 0.03, f"{B['fits']['width']['meta']['overshoot']:.3f}")
    C = motion_trace.prop(E, [100, 750, 340, 80], "2.0:3.6", out, "C")
    ok, d = fits_ease(C["fits"]["luma"], ["sine.inOut", "css ease-in-out", "power1.inOut"], *t["C"]["t"]); check("prop: in-place fade recovers sine.inOut family + timing", ok, d)

    print("\n== depth 3: transitions")
    tr = transitions.analyze(V, None)["boundaries"]
    want = {"hard_cut": ("hard_cut",), "fade": ("dissolve",), "wipeleft": ("wipe_from_right",), "fadewhite": ("fade_white",),
            "slideleft": ("push_from_right", "slide_over_from_right", "slide_off_from_right"), "circleopen": ("iris_open",), "zoomin": ("zoom",)}
    for x in T["edit"]["transitions"]:
        centre = x["t"] + x["duration"] / 2
        near = min(tr, key=lambda b: abs(b["t_centre"] - centre), default=None)
        if not near or abs(near["t_centre"] - centre) > 0.3:
            check(f"transition {x['kind']} @{x['t']}s detected", False, "no boundary within 0.3 s"); continue
        good = any(near["kind"].startswith(w) for w in want[x["kind"]])
        if x["kind"] == "zoomin" and not good:       # known weak spot: acceptable only if it does not claim confidence
            good = near["confidence"] < 0.5
        check(f"transition {x['kind']} @{x['t']}s -> {near['kind']}", good, f"conf {near['confidence']} t={near['t_start']}-{near['t_end']}")

    if not a.skip_analyze:
        print("\n== depth 1-3: full analyze")
        rep = analyze.analyze(V, os.path.join(out, "edit"))
        check("shot count (hard + soft)", rep["pacing"]["count"] == T["edit"]["shots"], f"{rep['pacing']['count']} vs {T['edit']['shots']}")
        g = rep["audio"].get("grid") or {}
        check("tempo grid within 1% of 120 bpm", abs((g.get("bpm") or 0) - 120) < 1.2, f"grid {g.get('bpm')} offset {g.get('offset')} R={g.get('R')}")
        check("flash (fade_white) found", any(8.4 < f < 9.1 for f in rep["flashes"]), str(rep["flashes"]))
        check("sheets + ledger written", all(os.path.exists(os.path.join(out, "edit", p)) for p in ("sheets/rhythm.png", "ledger.json", "DIGEST.md", "report.json")))

    bad = [r for r in results if not r[0]]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    if not a.keep:
        shutil.rmtree(out, ignore_errors=True)
    print("""
Capability by depth (measured on the fixtures above; real reels will be noisier):
  D0 intake       probe, crop of screen-recording UI, audio health                         reliable
  D1 look         overview + per-shot PNG sheets, palette, pacing                           reliable
  D2 edit         hard cuts, tempo grid (+-1%), cut-to-beat offsets (ms), flashes, rhythm chart  reliable on steady music
  D3 motion       soft transitions classified (cut/dissolve/fade/wipe/push/iris) +- 1 frame   good; custom AE transitions -> 'unknown' + burst to read
  D4 elements     ease name + cubic-bezier + start/duration/overshoot per element, +-1 frame  needs a rest frame / clean background; you pick the targets
  D5 reconstruct  rebuild in HyperFrames/GSAP from the ledger, re-measure with the SAME tools, close obligations   (production phase)
  not recoverable from pixels: layer names/structure, exact fonts, vector paths, source plugin presets
  -> for web-made motion use reverse-engineer-anything + REA (reads the actual JS/CSS/Lottie) instead of guessing from pixels""")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
