# CLAUDE.md — Project memory

## What this project is

A production repo for a faceless Instagram channel (`[TBD]`) that publishes **9:16 vertical,
narrated explainer reels** (about 30 to 75 seconds) in a **minimal black-and-white,
glowing line-art, 2D motion-graphics style** with **burned-in captions at the bottom**.

Topics: mindset, money, work, psychology, "why X feels Y" ideas.
Scripts come from the owner, other AI tools or the internet. Narration usually comes from
ElevenLabs. **Claude's job is to turn script + narration into a finished, rendered video in
the house style**, and to keep a growing, reusable component library.

## Read before any work

1. `docs/STYLE_GUIDE.md`: the visual rules. Follow them strictly.
2. `docs/COLOR_SYSTEM.md`: the colour concept (black / white / grey, glow levels, script-driven red).
3. `docs/BRAND_KIT.md`: colours, fonts, tone.
4. `docs/PIPELINE.md`: the production steps and folder layout.
5. `docs/REFERENCE_NOTES.md` plus `reference/` (video and frames): the target look.
6. `brand/tokens.css`: use these variables and never hard-code colours or fonts.
7. `docs/SKILLS.md`: which skill in `.claude/skills/` to load for which job.

## Tooling

- **Default framework: HyperFrames** (HTML/SVG/CSS + GSAP → MP4). Load the `hyperframes`
  skill first for any video work, then `motion-doctrine` before animating. For a narrated reel
  from a script use `faceless-explainer`; captions `embedded-captions`; VO timing, SFX and music
  `media-use`. Others in `.claude/skills/`: `hyperframes-core`, `hyperframes-animation`,
  `hyperframes-creative`, `hyperframes-keyframes`, `hyperframes-registry`, `hyperframes-cli`,
  `hyperframes-audio`, `hyperframes-studio`, `motion-graphics`, `general-video`,
  `captions-overlay`, `cut-the-curve`, `seam-craft`, `reverse-engineer-motion` (study a
  reference), `reel-mimic` (new video in a reference's style), `video-clone`, `oversized-cursor`.
  See `docs/SKILLS.md`, including the house rules that override skill defaults: our design
  system instead of skill presets, `episodes/NNN-slug/` instead of `videos/<project>/`.
- Analysis tools for reference teardowns: `tools/` (`bash setup.sh` once).
- Word-level timing: ElevenLabs timestamps if provided, otherwise `hyperframes transcribe`
  (Whisper) on the VO file.
- Output: 1080×1920, 30 fps, H.264 MP4, AAC audio.

## Hard rules

- **Look:** near-black stage, white/grey line art with soft glow, faceless round-head
  pictograms, one spotlight, a lot of negative space. No gradients except light falloff,
  no photos, no stock footage, no emoji, no 3D.
- **Colour (docs/COLOR_SYSTEM.md):** black, white and grey are the primary colours. White glows
  strongly, grey glows a little, black never glows. **Red** (with red glow) only when the
  script calls for it: one red element per scene, landing on its word. Other colours only as
  rare exceptions the script earns. Every colour call goes in the beat sheet's Colour column
  and is approved by the owner before building.
- **Every scene must visualise the sentence being spoken.** No decorative filler.
- **One idea per scene, one focal point per frame.**
- **Captions:** word-by-word, synced to the VO, in the bottom caption zone (see STYLE_GUIDE),
  with key words in italic serif. Never cover the focal object, and never put them in
  Instagram's UI dead zones.
- **Original work:** match the *genre and style*, but never copy the reference creator's
  name, handle, scripts, exact scenes or watermark. Never publish reference media.
- **Reusable:** build stage, figure, timer, tag, pill, caption and props as components in
  `components/` and reuse them across episodes.
- Before you render, run lint/check, snapshot key frames and compare them against
  `reference/frames/` for look and feel.

## Folder layout (create it if it's missing)

```
scripts/         episode scripts (SCRIPT_TEMPLATE format)  e.g. 001-easy-isnt-free.md
audio/vo/        narration files                           e.g. 001.mp3 (+ 001.timestamps.json)
audio/sfx/       sound effects (licensed, see ASSETS.md)
audio/music/     beds (or none: music is often added in the IG app)
components/      reusable HyperFrames pieces
episodes/NNN/    one HyperFrames project per episode
renders/         final MP4s (git-ignored if large)
reference/       reference video + frames (private study material, never published in a video)
brand/           tokens, logo, fonts
projects/<id>/   reference teardowns made by tools/ (analysis sheets, ledgers)
tools/           analysis scripts used by reverse-engineer-motion / reel-mimic
.claude/skills/  HyperFrames + motion skills (see docs/SKILLS.md)
```

## Episode workflow (short)

script → owner approves script → beat sheet (scene per sentence/beat, with a visual idea) →
**keyframe sheet → owner approves (GATE: no motion is rendered before this)** → VO timing →
build motion → captions → SFX/music → check → render → QA frames → export to
`renders/NNN-slug.mp4` + caption/hashtags text file.

**Keyframe sheet (every video, before any motion):** 30 fps. One still for **every change of
motion**: whenever something enters, moves, changes or leaves (could be every 1, 2 or 3 s, or
less). Each still is rendered from the real scene (not drawn separately), labelled with its
time (seconds + frame number), the VO phrase, what is new and how it arrives, with the IG safe
zone drawn. Hard cuts are marked. The owner checks design and placement on the sheet; nothing
moves until it is approved. Notes on the sheet → fix only what was named → new sheet.

## Owner preferences

- Owner = Nizam. Wants this exact *type* of edit and look, vertical, captions at bottom.
- Will "train" the session over time: when the owner corrects something, add it here
  under **Learned rules** below so it sticks.

## Learned rules

- 2026-12-07: **Colour concept.** Black, white and grey are the primary colours. White is
  always glowing; grey glows a little too. When the script calls for it, red can come in (as a
  red glow). Other colours are allowed only if the script really needs them. Mostly black,
  white, grey. Full rules: `docs/COLOR_SYSTEM.md`.
- 2026-12-07: **Skills come from the collaborator's repo `ShirokoKun/Motion-Reel-`.** Take only
  its skills, never its brand kit or assets, and never change, commit or push anything in that
  repo. Copies live in `.claude/skills/` here.
- 2026-12-07: **Keyframe sheet first, always.** 30 fps; a keyframe still at every change of
  motion; owner approves the sheet before anything else is built or rendered (same method as
  the collaborator's repo: keyframes are stills of the real scene, planned per VO phrase).
- 2026-12-07: The HyperFrames skill family comes from the owner's own fork
  `zephaniah04/hyperframes` (newer than the collaborator's copy) and is kept on one version.
  The owner's Remotion, FFmpeg, Whisper, MotionClone, taste-skill and ECC forks were reviewed and
  left out (reasons in `docs/SKILLS.md`).
