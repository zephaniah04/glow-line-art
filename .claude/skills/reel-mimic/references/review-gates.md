# Review gates (catch defects where they are made)

1. **Per shot, as soon as built**: render, then `contact_sheet.py burst out/video.mp4 --range a:b --out out/check/S3.png` at native fps; open it. Look for: pops (pose/prop swapped with no in-between), jumps, motion that should exist but does not, stiff whole-block rotation, text overflow/unreadable, clipped safe-area, banding/flicker. Reviewer should be a fresh context (a sub-agent or a separate pass that did not build it).
2. **Measure ours with the same tools**: run `reverse.py`/`motion_trace.py` on our render and compare to the reference ledger (shots/second, transition kinds, eased durations in frames). Differences > 30% need a reason in plan notes.
3. **Peak duel** (most important): `contact_sheet.py burst OURS --range a:b --vs REF --vs-range c:d --out out/check/peak_P1_vs_ref.png`. Verdict per peak: ours_better | equal | ref_better. `ref_better` blocks delivery.
4. **Whole film**: `qa_check.py out/video.mp4 --out out/check/qa` (freezes, black, flashes, cuts, hard cut to black at the end), then open every strip. Check audio exists and loudness is sane (`ffmpeg -i out/video.mp4 -af loudnorm=print_format=summary -f null -`).
5. **Fixes need evidence**: before/after crops of the same moment for each fix; the next review checks those first. Things only the user can supply (lyrics, logo, product photo) are `needs_user`, not defects.
Severity: `blocker` = visible at normal viewing speed -> send back; `polish` = visible only zoomed -> record, fix on the way.
