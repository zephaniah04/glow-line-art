---
name: reel-mimic
description: Reference video -> measured teardown -> plan mapped shot-by-shot -> motion graphics / reel edit built in HyperFrames (HTML + GSAP) -> side-by-side review against the reference -> delivered MP4. Use when the user supplies a reference reel and wants a new one "in this style", wants motion graphics plus real editing, or wants to add a new reusable style. Adapted from ReelMimic (edenfunf/reelmimic). Always run reverse-engineer-motion first for the teardown.
---

# reel-mimic

Distilled from ReelMimic (`.claude/skills/video-clone/SKILL.md`, `CONTRACT.md`, `motion-doctrine`, `cut-the-curve`, `motion-graphics`). We keep its method; we dropped its web app, multi-agent scheduler and non-vector engines for now.

**Goal is a moment that lands, not "no errors".** Find the 1-2 peaks of the reference (build -> breath -> hit on a beat -> hold) and spend the effort there.

## Flow (do each stage, tell the user in one line where we are)
1. **Intake**: reference file/URL + one-line brief (topic, length, ratio; defaults 15-30 s, 9:16 1080x1920 @30). User assets only; never fetch or reuse reference footage/music.
2. **Teardown**: load `reverse-engineer-motion`; `python3 tools/reverse.py <id> <src> --deep`; read the sheets; write `analysis/STYLE.md` + ledger. Trace the hero elements (D4) so we have real easings/durations to reuse.
3. **Plan** (`projects/<id>/plan.json` + `STORYBOARD.md`, schema `references/plan-schema.md`): every shot has `ref_shot`, `ref_what`, and a concrete `camera/motion` spec; times in seconds AND frames. Match the reference's shots/second, share of stills, and transition vocabulary within +-30%. Peaks designed first, marked `hero`.
4. **Approve** the plan with the user before building (unless told "you decide").
5. **Build** in HyperFrames (`references/hyperframes-notes.md`): `npx hyperframes init projects/<id>/build --non-interactive --example=blank`, read `/hyperframes` -> `/hyperframes-core`, animate with `/hyperframes-animation` rules, follow motion doctrine below. Use measured eases from the teardown, not guesses.
6. **Review gates** (`references/review-gates.md`): fresh-eyes review of every shot sheet and burst, `tools/qa_check.py`, peak-vs-reference burst (`contact_sheet.py burst ... --vs REF`). A peak that loses to the reference is not delivered.
7. **Deliver**: `out/video.mp4`, duration, resolution, one line per shot, and an honest list of what is weaker or substituted. Revisions: change only the shots named, re-render, re-review.

## Motion doctrine (from motion-doctrine / cut-the-curve; full text in .claude/skills/motion-doctrine and .claude/skills/cut-the-curve)
- How a scene exits decides how the next enters: same axis, same direction, matched speed, cut mid-motion on both sides. Pick ONE film "current" direction; reserve other vectors for meaning.
- Default seam = cut-the-curve: exit `power4.in`, entry `power4.out`, ~12% frame travel, fade done by ~30% of travel. Never crossfade as a default. 2-3 transition types per film, repeated.
- No idle wobble/breathe to fill time: every phase is staged reveals, camera with intent, UI life, animated sequence, or cursor-led action.
- Stillness 0.3-0.75 s before a climax. Entry <= ~800 ms; stagger total <= 500 ms. Avoid `bounce.out`/`elastic.out`; `back.out(1.4-1.7)` is fine.
- Every layout: build the static hero frame first, then animate toward it. Keep >= 80 px safe margin; check proof frames, not just lint.
- HyperFrames determinism: one paused GSAP timeline per composition, no `Math.random`/`Date.now`, no `repeat:-1`.

## Rules
- Learn technique, never copy assets/characters/logos/music/text from the reference. Lyrics only from user text.
- No flash or transition to hide a motion we could not do.
- Judge motion from consecutive frames (bursts at native fps), never from single stills.
- Add a style file when no existing one fits (`.claude/skills/video-clone/styles/_TEMPLATE.md` shape) under `styles/` in this skill folder; record new pitfalls there.
