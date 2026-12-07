# Skills in this repo (`.claude/skills/`)

Claude Code loads these automatically when a session opens this repo. They come from two places
(copied 2026-12-07):

- **The owner's fork of HyperFrames**, [zephaniah04/hyperframes](https://github.com/zephaniah04/hyperframes)
  (commit `748cda9`, CLI 0.8.145, = heygen-com/hyperframes): every `hyperframes*` skill, `general-video`,
  `motion-graphics`, `faceless-explainer`, `embedded-captions`, `media-use`. Taken as one matched set
  so their cross-references line up.
- **A collaborator's repo**, [ShirokoKun/Motion-Reel-](https://github.com/ShirokoKun/Motion-Reel-)
  (commit `d44f354`): `reel-mimic`, `reverse-engineer-motion`, `video-clone`, `motion-doctrine`,
  `cut-the-curve`, `seam-craft`, `captions-overlay`, `oversized-cursor`, and `tools/`.
  That repo is **read-only for us: never push, commit or change anything there.** Only skills were
  taken: none of its brand kits, client work, projects or assets.

## Which skill for what

| Task | Load | Notes |
|---|---|---|
| Any video build (start here) | `hyperframes` → `hyperframes-core` | HyperFrames = HTML/SVG/CSS + GSAP → MP4. The composition contract. |
| **A narrated reel from a script (our main job)** | `faceless-explainer` | Text/script → story → storyboard → frames → MP4, with no footage. Our exact genre. Use our design system (see house rules). |
| Voiceover, transcription, SFX, music, icons | `media-use` | One `resolve` verb for media. Our VO comes from the owner's ElevenLabs file; use this for word timing, SFX and music. Its bundled Pixabay SFX are not in this repo (see below). |
| Word-by-word captions | `embedded-captions` | The full caption workflow (35 styles, rails, timing). For our reels use the quiet rail styled with our tokens; skip the flashy VFX styles. |
| Working in the HyperFrames Studio preview | `hyperframes-studio` | Plan / storyboard order, timeline layout, safe zones. |
| Animating anything | `motion-doctrine` (first), `hyperframes-animation` | Motion law: how a scene exits decides how the next enters. Rules index + scene blueprints. |
| Short, design-led motion pieces (our reels) | `motion-graphics` | Closest match to our format. |
| Longer / multi-scene videos | `general-video` | Scene planning across a whole video. |
| Palettes, type, narration, beat planning | `hyperframes-creative` | Our own brand rules (`brand/`, `docs/COLOR_SYSTEM.md`) win over its defaults. |
| Keyframe stills before motion | `hyperframes-keyframes` | Plan the hero frame of each beat, then animate toward it. |
| Ready-made effects (film grain, glow, transitions…) | `hyperframes-registry` | Search the catalog before hand-building a named effect. |
| Render, preview, lint, snapshot, transcribe | `hyperframes-cli` | `npx hyperframes check / snapshot / render / transcribe`. |
| VO, SFX, music in the composition | `hyperframes-audio` | |
| Caption layering rule | `captions-overlay` | Captions are an overlay on top of the film. Our caption zone and style are in `docs/STYLE_GUIDE.md`. |
| Scene-to-scene transitions | `cut-the-curve`, `seam-craft` | Velocity-matched seams; fixes white flashes at cuts. |
| Study a reference video | `reverse-engineer-motion` | Measured teardown: shot list, transitions, easing. Uses `tools/` (run `bash setup.sh` once). |
| New video "in the style of" a reference | `reel-mimic` | Teardown → plan → build → side-by-side review → MP4. |
| Style routing for a reference | `video-clone` | Written in Chinese. Routes a reference to a production style; `styles/faceless-explainer.md` and `styles/motion-graphics.md` are the relevant ones. |
| Cursor-led UI scenes | `oversized-cursor` | Rarely needed for our format. |

The kit's original CLAUDE.md also mentioned `reverse-any-video` and `style-sampling`: use
`reverse-engineer-motion` and `reel-mimic` instead. `motion-principles` is an Anthropic skill that
some sessions have built in.

**Transcription (Whisper)** is covered three ways: `npx hyperframes transcribe` (whisper.cpp),
`media-use` transcription, and `python tools/transcribe.py` (faster-whisper, in `requirements.txt`).
No separate Whisper skill is needed. **FFmpeg** is a program, not a skill: HyperFrames and `tools/`
call it directly (it must be installed; `python tools/doctor.py` checks).

## House rules that override any skill

1. `brand/tokens.css` and `docs/COLOR_SYSTEM.md` decide colour: black / white / grey base,
   white glows, grey glows a little, red only when the script calls for it. When a skill asks you
   to pick a design preset or palette (e.g. `faceless-explainer` Step 2, `hyperframes-creative`),
   don't pick one: write the project's `frame.md` from our tokens and style guide.
2. `docs/STYLE_GUIDE.md` decides layout zones, captions and scene grammar.
3. Episodes live in `episodes/NNN-slug/`. When a skill says `videos/<project>/`, use that instead.
   The analysis tools write reference teardowns to `projects/<id>/analysis/`.
4. The owner approves the beat sheet / storyboard (colour column included) before building.
5. Narration is the owner's ElevenLabs file. Don't generate a TTS voice unless the owner asks.

## Tools (`tools/`)

The generic analysis scripts that `reverse-engineer-motion` and `reel-mimic` call, also copied
from the collaborator's repo: `reverse.py`, `analyze.py`, `transitions.py`, `motion_trace.py`,
`easing.py`, `contact_sheet.py`, `locate.py`, `qa_check.py`, `ledger.py`, `transcribe.py`,
`new_project.py`, `common.py`, `fixtures.py`, `selftest.py`, `doctor.py`.
Setup: `bash setup.sh && source .venv/bin/activate && python tools/selftest.py`.

## Licenses

Copied skills keep their original licenses (see `.claude/skills/_licenses/`):
- `hyperframes*`, `general-video`, `motion-graphics`, `faceless-explainer`, `embedded-captions`,
  `media-use`: heygen-com/hyperframes (owner's fork), Apache-2.0, © 2026 HeyGen, Inc.
  Fonts inside `embedded-captions`: see `_licenses/embedded-captions-FONTS.md`.
- `captions-overlay`, `cut-the-curve`, `motion-doctrine`, `oversized-cursor`, `seam-craft`:
  heygen-com/hyperframes `.claude/skills/`, Apache-2.0, © 2026 HeyGen, Inc. (via reelmimic).
- `video-clone`: edenfunf/reelmimic, MIT.
- `reel-mimic`, `reverse-engineer-motion`, `tools/`: written in ShirokoKun/Motion-Reel-, adapted from
  reelmimic (MIT) and morluto/rea (MIT). Paths inside `reel-mimic` and `reverse-engineer-motion` were
  changed to point at this repo's layout.

## Not included on purpose

- **Pixabay sound effects** from `media-use/audio/assets/sfx/` (19 mp3s): the Pixabay Content License
  doesn't allow redistributing them as standalone files, and this repo is public. `CREDITS.md` and
  `manifest.json` list them; download them from Pixabay locally if you want them (they're git-ignored).
- Other HyperFrames skills (`music-to-video`, `pr-to-video`, `product-launch-video`, `slideshow`,
  `talking-head-recut`, `figma`, `remotion-to-hyperframes`): different formats from ours.
- The owner's forks of **Remotion** (a second video framework: we standardise on HyperFrames),
  **FFmpeg** and **Whisper** (program source code, not skills; covered above), **MotionClone**
  (AI video-diffusion research, needs a large GPU, makes realistic AI video, not vector motion
  graphics), **taste-skill** (website/UI design taste) and **ECC** (coding-agent toolkit).

## Refreshing the skills later

Pull the latest version into a **separate, throwaway clone** (sync the owner's HyperFrames fork with
upstream first, or clone heygen-com/hyperframes), then copy the skill folders over the ones here,
keep the `hyperframes*` family on one version, and commit in this repo. Never commit or push from
the collaborator's clone. Or run `npx hyperframes skills update` inside a project.
