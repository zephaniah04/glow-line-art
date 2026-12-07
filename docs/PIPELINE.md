# Production Pipeline

```
1 Script ──► 2 Beat sheet ──► 3 Narration ──► 4 Timing ──► 5 Build ──► 6 Audio mix ──► 7 Render & QA ──► 8 Post
```

### 1. Script (owner)
From anywhere (self, Claude, ChatGPT, Gemini, the internet). Rewrite it into
`docs/SCRIPT_TEMPLATE.md` format and save it as `scripts/NNN-slug.md`. 90–180 words.
If the source is someone else's script, **rewrite it in your own words**.

### 2. Beat sheet (Claude → owner approves)
Claude splits the script into beats (one sentence or clause each) and writes for each one:
visual idea, scene pattern (STYLE_GUIDE §6), headline number, pill verdict, emphasis words,
SFX. Saved into the same script file under `## Beat sheet`. **Owner approves before building.**

### 3. Narration (owner, ElevenLabs)
Paste the clean narration text (no stage directions) into ElevenLabs and export
`audio/vo/NNN.mp3` (and `NNN.timestamps.json` if available).

### 4. Timing
Word timestamps from ElevenLabs, or `hyperframes transcribe audio/vo/NNN.mp3`.
Claude maps each beat to its start/end time. The video length = VO length + about 1.5 s tail.

### 5. Build (Claude, HyperFrames)
`episodes/NNN/`: one sub-composition per scene, built from `components/`, using `brand/tokens.css`.
Caption track built from the word timestamps (`embedded-captions` skill).

### 5b. Keyframe sheet (Claude → owner approves) — GATE
Before any motion is rendered: build the scenes, then render a still at **every change of motion**
(each entrance, move, change or exit; typically every 1–3 s) at 30 fps. Lay them out as one sheet:
time (s + frame), VO phrase, what's new, how it arrives, IG safe zone drawn, hard cuts marked.
Save as `episodes/NNN/kf/KEYFRAME_SHEET_vN.png`. **Wait for approval.** Notes → change only what
was named → new sheet. Only then animate and render.

### 6. Audio
VO + SFX on beat hits + optional music bed (or leave music for the IG app). Loudness per ASSETS.md.

### 7. Render & QA
`hyperframes check` → snapshots of 6–8 key frames → compare against `reference/frames/` →
render `renders/NNN-slug.mp4` (1080×1920, 30 fps, H.264, about 12–16 Mbps, AAC 192 kbps).
QA checklist:
- [ ] Every beat has a visual that matches the words
- [ ] Captions in sync (±2 frames), nothing in the IG UI zones
- [ ] One focal point per frame, glow consistent
- [ ] Hook visible in frame 1, no black first frame
- [ ] Audio levels OK, no clipping

### 8. Post
`renders/NNN-slug.txt` with the caption, hashtags, pinned-comment question, cover frame time.
Upload as a Reel, pick the cover, add music in-app if needed.
