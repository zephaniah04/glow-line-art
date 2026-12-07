---
name: reverse-engineer-motion
description: Take apart a reference reel / motion graphic / animated web page and recover HOW it was made - shot list, edit rhythm, transitions, per-element motion with fitted easing, palette, type - as measured evidence with contact-sheet PNGs and an observed/derived/inferred/unknown ledger. Use whenever the user shares a reference video or link to analyze, asks "how was this made / what easing / what's the timing", wants contact sheets, or before reconstructing any motion. Adapted from REA (reverse-engineer-anything) for video and motion.
---

# reverse-engineer-motion

Method from REA ([morluto/rea](https://github.com/morluto/rea), skill `reverse-engineer-anything`, MIT), applied to pixels and web motion. One rule above all:
**every claim says how we know it.** Observed (a tool measured it / it is visible in a cited frame), derived (computed by a stated method), inferred (our reading, with `why`), unknown (with what would resolve it). Absence is never evidence; a bounded search that finds nothing is `unknown`.

## 0. Route the target first
| Target | Use |
|---|---|
| Video file / screen recording / URL (pixels only) | `tools/` below (this skill) |
| Web page or web-made animation (CSS/GSAP/Lottie/canvas) | REA reads the real code: `npx -y rea-agents@latest analyze-web-bundle`, `inspect-web-page`, `capture-browser-scenario` (needs Chrome with `--remote-debugging-port`). Or screen-capture it to mp4 and use `tools/`. Source beats pixels: eases/durations are literals in JS/CSS. |
| Lottie `.json` | Read it directly: keyframes + bezier handles are in the file. |
| After Effects / Rive / Premiere project | Not recoverable from a render. Say so. Pixels give timing, not layer structure. |

## 1. Depth ladder (go as deep as the question needs, no deeper)
| D | Question | Command | Trust |
|---|---|---|---|
| 0-3 | what is it, how is it edited | `python3 tools/reverse.py <id> <file-or-url>` | reliable |
| 3 | which transitions, exactly where | included (`transitions/*.png` bursts, `report.json#transitions`) | good; custom AE transitions come back `unknown`/low confidence -> read the burst, name it yourself |
| 4 | how does ONE element move | `tools/motion_trace.py suggest / track / silhouette / prop` | +-1 frame, ease name + cubic-bezier + overshoot |
| 5 | can we rebuild it | rebuild (reel-mimic), re-measure with the SAME tools, diff against ledger | closes obligations |

Validated on synthetic ground truth: `python3 tools/selftest.py` (17 checks: eases power3/expo/back/sine recovered with timing within 0.06 s; 6/7 transition types classified, the 7th flagged low-confidence; tempo within 1%).

## 2. Procedure
1. `python3 tools/reverse.py <id> <src> --deep`. **Open the PNGs** (Read them): `sheets/overview_*.png`, `sheets/shots_p*.png`, `sheets/rhythm.png`, `transitions/*.png`, `deep/shot_XX/suggest.png`, `bursts/*`. Numbers point, eyes decide.
2. Write `analysis/STYLE.md` from the template (what you SEE: hook, shot table, palette, type, motion language, rhythm, peaks, borrow/don't-copy).
3. Peaks: for each `audio.peak_candidates` / flash, look at its burst; record build -> breath -> hit -> after as `inferred` with `why`.
4. Pick elements worth tracing (hero text, badge, UI card). Get a box without guessing coordinates: `contact_sheet.py frame ... --grid`, then `locate.py overlay/region/final/mark` (pick numbered strips, then LOOK at the marked box).
5. Trace by element type: textured thing that stays visible -> `track --at <rest frame>`; grows from nothing / enters from off-screen / flat shape -> `silhouette --bg-at <empty frame>`; fades or recolours in place -> `prop`. Range must include a resting plateau before AND after the move, else the tool warns the duration is unreliable.
6. Read fits honestly: RMSE < 0.03 good, 0.03-0.06 plausible, > 0.06 poor (multi-stage, spring, or tracking lost). `AMBIGUOUS` means top candidates are within noise: report the family (e.g. "power3-4.out"), not one name. Always also keep the free `cubic-bezier(...)` and duration in frames: that is what you rebuild with.
7. Record every finding: `python3 tools/ledger.py add <analysis> --kind observed|derived|inferred|unknown ...`; `ledger.py check` must pass (evidence files exist, inferred has why, unknown has next).

## 3. Pitfalls (each one costs a wrong conclusion)
- Check source fps first. A 24->30 conversion with blending or a platform re-encode shifts timing by frames. Report timing in frames AND seconds.
- Motion blur and codec smear: sub-frame claims are not justified; do not report timing finer than 1 frame.
- Tempo from librosa can be 2x/0.5x off; `audio.grid` (onset phase fit) says "a grid fits", not which octave. Confirm by ear/cuts.
- `motion` in shot_details is whole-frame motion (optical flow of textured pixels). It says nothing about individual elements.
- Soft transitions hide inside "one long shot" if you only run a cut detector. Always use `transitions/`.
- Screen recordings: the tool crops phone UI bands; check `report.json#crop` and that `analysis/_media/proxy.mp4` is the picture you meant.
- Names describe what pixels did, not what the editor called the preset. Never assert a plugin/preset name as fact.
- Large PNG sheets: view pages one at a time; page 1 first.

## 4. Done means
`DIGEST.md` + sheets + `STYLE.md` + `ledger.json` (passes `check`) exist, open unknowns are listed to the user, and nothing in the ledger claims more than its evidence. Tell the user honestly what depth was reached and what was not.

## Rules
Learn technique and structure only. Do not copy footage, characters, logos, music or text from a reference into our output. Media in `projects/*/inputs` and `analysis/_media` is gitignored; sheets, JSON and ledgers are committed.
