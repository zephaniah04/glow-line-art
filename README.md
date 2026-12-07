# Reel Style Kit — Minimal Monochrome Motion-Graphics Explainers

Starter kit for a faceless Instagram channel that publishes **short vertical explainer videos**
(mindset, money, psychology, careers, "hidden truths") in a **minimal black-and-white,
glowing line-art, motion-graphics style** with a narrated voiceover and burned-in captions.

> Channel name / handle: **`[TBD]`**. Replace every `[TBD]` after you decide.

---

## What this style is called

There is no single official name. Use these terms when searching, hiring or briefing tools:

| Term | What it covers |
|---|---|
| **2D motion-graphics explainer** | The overall format: animated shapes, icons, text and simple characters explaining one idea |
| **Minimalist monochrome / black-and-white motion graphics** | The colour treatment: near-black background, white elements, grey mid-tones |
| **Glow line-art / neon line-art animation** | White outline drawings with a soft glow, like light on a dark stage |
| **Pictogram / faceless-character animation** (Isotype style) | Round-head, no-face, simple-body figures |
| **Kinetic typography** | Text that animates in sync with the voice (pill labels, word-by-word captions, counters) |
| **Faceless "storytelling" or "theory" reels** | The genre on Instagram/TikTok/YouTube Shorts |

Short description for a brief:
**"Minimal black-and-white 2D motion-graphics explainer with glowing line-art pictograms,
spotlight lighting, kinetic typography and word-by-word captions, 9:16 vertical."**

## Can it be made with Claude? Yes.

Everything in the reference is vector shapes, text and timed animation. That is exactly what
**HyperFrames** (HTML/CSS/SVG + GSAP rendered to MP4) handles well, and it is installed in this
Claude setup. Alternatives: After Effects, Remotion, Motion Canvas, Rive, Jitter.

---

## Colour concept (decided)

**Black, white and grey** are the primary colours. **White glows**, **grey glows a little**,
black never glows. **Red** (always as a red glow) comes in only when the script calls for it,
one red element per scene. Other colours only as rare exceptions. Full rules:
[`docs/COLOR_SYSTEM.md`](docs/COLOR_SYSTEM.md). Preview: [`brand/preview.html`](brand/preview.html).

## What's in this repo

```
glow-line-art/
├── README.md                ← you are here
├── CLAUDE.md                ← memory / standing instructions for the Claude session in the repo
├── docs/
│   ├── COLOR_SYSTEM.md      ← black / white / grey, glow levels, script-driven red
│   ├── BRAND_KIT.md         ← colours, fonts, logo, voice, tone
│   ├── STYLE_GUIDE.md       ← visual language, layout, scene grammar, motion rules, captions
│   ├── ASSETS.md            ← every asset type, where it comes from, licensing
│   ├── PIPELINE.md          ← script → voice → timing → animation → render → post
│   ├── SCRIPT_TEMPLATE.md   ← how to write and format a script so it can be animated
│   ├── REFERENCE_NOTES.md   ← breakdown of the reference reel (stills + full 68 s video)
│   └── SKILLS.md            ← which skill to load for which job, sources, licenses
├── brand/
│   ├── tokens.css           ← design tokens as CSS variables (drop into compositions)
│   ├── tokens.json          ← same tokens as JSON
│   └── preview.html         ← open in a browser: the colour + glow system on one page
├── scripts/
│   └── example-001.md       ← an original example script in the template format
├── reference/
│   └── frames/              ← frames captured from the reference reel (private study only)
├── .claude/skills/          ← 22 HyperFrames + motion skills (your HyperFrames fork + ShirokoKun/Motion-Reel-)
├── tools/                   ← reference-analysis scripts used by the teardown skills
├── setup.sh, requirements.txt ← one-time Python setup for tools/
```

## How to use it in a new session

1. Open a new Claude Code session on this repo. `CLAUDE.md` and `.claude/skills/` load automatically.
2. First prompt suggestion:
   > Read CLAUDE.md and everything in docs/. Then study reference/reference-01.mp4 and
   > reference/frames/. Build a reusable HyperFrames component library for this style
   > (stage, spotlight, pictogram figure, timer, price tag, pill label, caption track),
   > then make a 10-second style test.
3. Then for each video: drop a script in `scripts/`, drop the narration in `audio/vo/`,
   and ask Claude to make episode N.

## Open decisions (fill in later)

- [ ] Channel name and handle
- [x] Accent colour: monochrome base + script-driven red glow (see docs/COLOR_SYSTEM.md)
- [ ] ElevenLabs voice (name and ID) and settings
- [ ] Logo / watermark
- [ ] Posting cadence and content pillars
