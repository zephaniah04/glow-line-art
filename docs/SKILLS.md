# Skills in this repo (`.claude/skills/`)

Claude Code loads these automatically when a session opens this repo. They were **copied** on
2026-12-07 from a collaborator's repo, [ShirokoKun/Motion-Reel-](https://github.com/ShirokoKun/Motion-Reel-)
(commit `d44f354`). That repo is **read-only for us: never push, commit or change anything there.**
Only skills were taken: none of its brand kits, client work, projects or assets.

## Which skill for what

| Task | Load | Notes |
|---|---|---|
| Any video build (start here) | `hyperframes` → `hyperframes-core` | HyperFrames = HTML/SVG/CSS + GSAP → MP4. The composition contract. |
| Animating anything | `motion-doctrine` (first), `hyperframes-animation` | Motion law: how a scene exits decides how the next enters. Rules index + scene blueprints. |
| Short, design-led motion pieces (our reels) | `motion-graphics` | Closest match to our format. |
| Longer / multi-scene videos | `general-video` | Scene planning across a whole video. |
| Palettes, type, narration, beat planning | `hyperframes-creative` | Our own brand rules (`brand/`, `docs/COLOR_SYSTEM.md`) win over its defaults. |
| Keyframe stills before motion | `hyperframes-keyframes` | Plan the hero frame of each beat, then animate toward it. |
| Ready-made effects (film grain, glow, transitions…) | `hyperframes-registry` | Search the catalog before hand-building a named effect. |
| Render, preview, lint, snapshot, transcribe | `hyperframes-cli` | `npx hyperframes check / snapshot / render / transcribe`. |
| VO, SFX, music in the composition | `hyperframes-audio` | |
| Captions | `captions-overlay` | Captions are an overlay on top of the film. Our caption zone and style are in `docs/STYLE_GUIDE.md`. |
| Scene-to-scene transitions | `cut-the-curve`, `seam-craft` | Velocity-matched seams; fixes white flashes at cuts. |
| Study a reference video | `reverse-engineer-motion` | Measured teardown: shot list, transitions, easing. Uses `tools/` (run `bash setup.sh` once). |
| New video "in the style of" a reference | `reel-mimic` | Teardown → plan → build → side-by-side review → MP4. |
| Style routing for a reference | `video-clone` | Written in Chinese. Routes a reference to a production style; `styles/faceless-explainer.md` and `styles/motion-graphics.md` are the relevant ones. |
| Cursor-led UI scenes | `oversized-cursor` | Rarely needed for our format. |

The kit's original CLAUDE.md also mentioned `embedded-captions`, `media-use`, `reverse-any-video`,
`style-sampling` and `motion-principles`. Those are not in the collaborator's repo. Use
`captions-overlay` + `hyperframes-cli transcribe` for captions, `reverse-engineer-motion` for
reverse-any-video, and `reel-mimic` for style-sampling. `npx hyperframes init` can also install
the full upstream HyperFrames skill set into `~/.claude/skills` for a session.

## House rules that override any skill

1. `brand/tokens.css` and `docs/COLOR_SYSTEM.md` decide colour: black / white / grey base,
   white glows, grey glows a little, red only when the script calls for it.
2. `docs/STYLE_GUIDE.md` decides layout zones, captions and scene grammar.
3. Episodes live in `episodes/NNN/` (not `projects/`). The analysis tools write reference
   teardowns to `projects/<id>/analysis/`.

## Tools (`tools/`)

The generic analysis scripts that `reverse-engineer-motion` and `reel-mimic` call, also copied
from the collaborator's repo: `reverse.py`, `analyze.py`, `transitions.py`, `motion_trace.py`,
`easing.py`, `contact_sheet.py`, `locate.py`, `qa_check.py`, `ledger.py`, `transcribe.py`,
`new_project.py`, `common.py`, `fixtures.py`, `selftest.py`, `doctor.py`.
Setup: `bash setup.sh && source .venv/bin/activate && python tools/selftest.py`.

## Licenses

Copied skills keep their original licenses (see `.claude/skills/_licenses/`):
- `hyperframes*`, `general-video`, `motion-graphics`, `captions-overlay`, `cut-the-curve`,
  `motion-doctrine`, `oversized-cursor`, `seam-craft`: from heygen-com/hyperframes, Apache-2.0,
  © 2026 HeyGen, Inc. (via edenfunf/reelmimic).
- `video-clone`: edenfunf/reelmimic, MIT.
- `reel-mimic`, `reverse-engineer-motion`, `tools/`: written in ShirokoKun/Motion-Reel-, adapted from
  reelmimic (MIT) and morluto/rea (MIT). Paths inside `reel-mimic` and `reverse-engineer-motion` were
  changed to point at this repo's layout.

## Refreshing the skills later

Pull the collaborator's latest version into a **separate, throwaway clone**, then copy the skill
folders over the ones here and commit in this repo. Never commit or push from that clone.
