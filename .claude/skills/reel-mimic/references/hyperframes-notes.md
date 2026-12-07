# HyperFrames notes (verified in this environment, 2026-10-14)

HyperFrames (heygen-com/hyperframes, Apache-2.0) renders video from HTML + a seekable (paused GSAP) timeline. ReelMimic builds its vector/motion-graphics lane on it. Its skill library is copied into this repo at `.claude/skills/hyperframes*`.

Verified here: `npx -y hyperframes@0.8.157 init <dir> --non-interactive --example=blank` works; `npx hyperframes browser ensure` downloaded Chrome Headless Shell; default starter rendered 300 frames (10 s) in ~22 s on 4 CPU, software GPU. Not installed (optional): whisper-cpp (transcription), Kokoro TTS, MusicGen. Docker not running (not needed for local render).

Loop: `init` -> edit `index.html` / `compositions/*.html` -> `npx hyperframes check` (lint + layout) -> `npx hyperframes snapshot --at 0.5,1.2,...` (proof frames: LOOK) -> `npx hyperframes render . -o out/video.mp4`.
Catalog before hand-building any named effect: `npx hyperframes catalog --query "<the move in plain words>" --json`.
Note: `init` may refresh a global skills set under `~/.claude/skills`; in a cloud session that is ephemeral.
Pin the CLI version in the project's package.json (init does) so renders stay reproducible.
Read first: `.claude/skills/hyperframes-core/SKILL.md` (composition contract), `hyperframes-animation/rules-index.md` + `blueprints-index.md`, `motion-graphics/SKILL.md` (short design-led pieces), `general-video/SKILL.md` (longer / multi-scene).
