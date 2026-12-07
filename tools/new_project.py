#!/usr/bin/env python3
"""new_project.py — scaffold projects/<id>/ for one reference (or one reel we are making).

    python3 tools/new_project.py <id> [--brief "what we want from this reference"] [--source path-or-url]

projects/<id>/
  brief.md            what we want from this reference / what we are making (you or the user write it)
  inputs/             raw references, user assets (gitignored: media stays on the user's side)
  analysis/           measurements + sheets + ledger (sheets/JSON are committed; analysis/_media is not)
    STYLE.md          what you SEE (analyst-written, from the sheets)  <- template below
    ledger.json       claims with evidence: observed / derived / inferred / unknown  (see reverse-engineer-anything)
  plan.json / STORYBOARD.md   our plan, mapped shot-by-shot to the reference (written later)
  build/ out/         production (HyperFrames project) and renders (gitignored media)
"""
import argparse, os, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir

STYLE_TEMPLATE = """# STYLE — {id}

> Written by looking at analysis/sheets/*.png and analysis/transitions/*.png. Numbers live in report.json; this file is what the numbers cannot say.
> Every sentence should be checkable against a frame. Mark guesses as *(inferred)*.

**Medium** (first line, required): 2d-vector | 2d-painted | 2d-pixel | 2d-paper | 2d-lineart | 2d-cel | 3d-stylized | 3d-photoreal | live-action | mixed (say which)

## Hook (first 1-2 s)
What is on screen at 0.0s, what moves first, what is the first change, and when does the first cut/transition land?

## Shot table
| # | t | what is on screen | what moves (element, direction, ease if measured) | transition in | text on screen |
|---|---|---|---|---|---|

## Palette & light
Background colours per shot, accent colour(s), contrast approach, gradients/grain/glow. (hex from report.json dominant colours)

## Type
Typeface class (grotesk/serif/mono/hand), weight, case, size relative to frame, animation (per-letter/word/line), safe-area use.

## Motion language
The 3-5 recurring moves (e.g. "text slams in from below with overshoot, 8 frames", "whip pan between scenes"). For each: example timecode + measured ease/duration if tracked.

## Edit rhythm
Shots/second, shortest/longest, where it speeds up or holds, cut-to-beat behaviour (report.json#cut_beat_alignment), where silence/stillness is used.

## Peaks (the 1-2 moments that hit)
Build -> hold(breath) -> hit -> after. Timecodes, what makes it land (see analysis/bursts/).

## What to borrow / what NOT to copy
Technique and structure only. No footage, characters, logos, brand marks or music from the reference.
"""

BRIEF_TEMPLATE = """# Brief — {id}

Created {date}

## What we want from this reference
{brief}

## Constraints
- Format: (e.g. 9:16 1080x1920 @30, 15-30 s)
- Music: (user-provided file | none)
- Assets we may use: (user-provided only; list)
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id"); ap.add_argument("--brief", default="(fill in)"); ap.add_argument("--source")
    a = ap.parse_args()
    root = project_dir(a.id)
    if os.path.exists(root):
        print("exists:", root); return
    for d in ("inputs", "analysis", "build", "out"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    open(os.path.join(root, "brief.md"), "w").write(BRIEF_TEMPLATE.format(id=a.id, date=datetime.date.today().isoformat(), brief=a.brief))
    open(os.path.join(root, "analysis", "STYLE.md"), "w").write(STYLE_TEMPLATE.format(id=a.id))
    if a.source and os.path.isfile(a.source):
        import shutil; shutil.copyfile(a.source, os.path.join(root, "inputs", os.path.basename(a.source)))
    print("created", root)


if __name__ == "__main__":
    main()
