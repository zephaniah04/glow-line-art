#!/usr/bin/env python3
"""reverse.py — one command: reference video -> project folder -> every measurement and sheet we can make.

    python3 tools/reverse.py <id> <file-or-url> [--deep] [--brief "..."]

Always (depth 0-3):  intake/crop/audio health, overview + per-shot PNG sheets, hard AND soft transitions with dense bursts,
                     global motion + look per shot, tempo grid, cut-to-beat alignment, energy/rhythm chart, flashes,
                     ledger.json (observed/derived/inferred/unknown), DIGEST.md.
--deep (depth 4 prep): dense bursts at every audio peak and flash, and a motion heat map + numbered candidate boxes for
                     every shot (analysis/deep/). It does NOT pick targets for you: choose elements by looking, then run
                     tools/motion_trace.py (track / silhouette / prop) on them.

Open sheets/*.png and transitions/*.png yourself. Then write analysis/STYLE.md and extend analysis/ledger.json.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir, load_json
import new_project, analyze, contact_sheet, motion_trace


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id"); ap.add_argument("src"); ap.add_argument("--deep", action="store_true"); ap.add_argument("--brief", default="(fill in)")
    ap.add_argument("--cut-threshold", type=float, default=22.0)
    a = ap.parse_args()
    root = project_dir(a.id)
    if not os.path.exists(root):
        sys.argv = ["new_project", a.id, "--brief", a.brief] + (["--source", a.src] if os.path.isfile(a.src) else [])
        new_project.main()
    out = os.path.join(root, "analysis")
    rep = analyze.analyze(a.src, out, a.cut_threshold)
    media = os.path.join(out, rep["analysed"])
    p = rep["pacing"]
    print(f"\n[{a.id}] {rep['video']['width']}x{rep['video']['height']} {rep['video']['fps']}fps {rep['video']['duration']:.1f}s · {p['count']} shots · mean {p['mean_shot_s']}s")
    print("transitions:", ", ".join(f"{t['kind']}@{t['t_centre']}s" for t in rep["transitions"]) or "none")
    if a.deep:
        os.makedirs(os.path.join(out, "bursts"), exist_ok=True); os.makedirs(os.path.join(out, "deep"), exist_ok=True)
        dur = rep["video"]["duration"]
        for pk in rep["audio"].get("peak_candidates", []):
            t = pk["t"]; contact_sheet.burst(media, f"{max(t - 0.6, 0):.2f}:{min(t + 0.6, dur):.2f}", os.path.join(out, "bursts", f"peak_{t:.2f}s_{pk['kind']}.png"), cols=12, w=150)
        for t in rep["flashes"]:
            contact_sheet.burst(media, f"{max(t - 0.3, 0):.2f}:{min(t + 0.4, dur):.2f}", os.path.join(out, "bursts", f"flash_{t:.2f}s.png"), cols=10, w=150)
        for d in rep["shot_details"]:
            if d["duration"] < 0.4:
                continue
            motion_trace.suggest(media, f"{d['start']:.3f}:{d['end']:.3f}", os.path.join(out, "deep", f"shot_{d['shot']:02d}"))
    print("\nNEXT: open", os.path.join(out, "sheets"), "and", os.path.join(out, "transitions"), "-> write STYLE.md -> extend ledger.json")
    if a.deep:
        print("      deep/shot_XX/suggest.png shows candidate boxes; track one with tools/motion_trace.py")


if __name__ == "__main__":
    main()
