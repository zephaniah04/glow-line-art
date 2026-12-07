# Brand Kit

## Identity

| | |
|---|---|
| Channel name | `[TBD]` (ideas: *Quiet Ledger*, *Unsaid*, *The Long Way*, *Paid Earlier*, *Mono Minds*) |
| Handle | `@[TBD]` |
| One-liner | "Short animated truths about money, work and the mind." |
| Format | 9:16 faceless animated explainers, 30–75 s, narrated, captioned |
| Personality | Calm, sharp, slightly philosophical. A quiet narrator in a dark room with one light on. |

## Colour palette

Mostly monochrome. The light *is* the colour. Full rules: **`docs/COLOR_SYSTEM.md`**.

| Token | Hex | Use |
|---|---|---|
| `--bg` | `#0A0A0B` | Stage / background (not pure black, so banding stays hidden after IG compression) |
| `--bg-deep` | `#050506` | Vignette edges |
| `--ink` | `#F4F4F1` | Main line art, primary text, figures |
| `--ink-soft` | `#BDBDB8` | Secondary text, small labels |
| `--ink-dim` | `#6B6B68` | Background props, inactive figures, ghost elements |
| `--ink-faint` | `#2A2A2C` | Floor lines, grids, far-away props |
| `--glow` | `rgba(255,255,255,0.55)` | Strong glow around white line art and lights |
| `--grey-glow` | `rgba(189,189,184,0.28)` | Soft glow around grey elements (grey glows a little) |
| `--light-cone` | `rgba(255,255,255,0.10)` | Spotlight cone / door light spill |
| `--red` | `#FF4D3D` | Script-driven accent with `--red-glow` `rgba(255,77,61,0.60)`. Only when the line calls for it |

### Accent decision: decided 2026-12-07

**Monochrome base + script-driven red glow.** Black, white and grey are the primary colours.
White glows, grey glows a little. **Red** (`#FF4D3D`, always glowing) comes in only when the
script's meaning calls for it: danger, loss, a mistake, a warning, the trap. One red element
per scene at most, and many videos will have no red at all. Other colours (green, gold, blue)
are allowed as rare exceptions when the script needs them. See `docs/COLOR_SYSTEM.md`.

## Typography (all free, OFL: Google Fonts)

| Role | Font | Weight / style | Notes |
|---|---|---|---|
| Big numbers / timers | **Inter** | 300 Light, tabular numbers | `font-variant-numeric: tabular-nums` so digits don't wobble |
| Small labels under numbers | **Inter** | 500, UPPERCASE, letter-spacing 0.25em, small | e.g. "TWO MINUTES" |
| Pill labels | **Inter** | 700, UPPERCASE, letter-spacing 0.12em | dark text on a white pill |
| Captions | **Inter** | 600 | sentence case, word by word |
| Emphasis words | **Instrument Serif** | Italic | e.g. "like a *rip-off*." The serif italic is the signature flourish |
| Price tags / small UI | **Inter** | 700 | |

Fallback stack: `Inter, "Helvetica Neue", Arial, sans-serif` / `"Instrument Serif", Georgia, serif`.

## Logo / watermark

- `[TBD]`: keep it a simple monoline mark (for example a circle with a single line, or the
  initials in Instrument Serif italic), white on black.
- Profile picture: the mark on `--bg` with a soft glow.
- In-video watermark: optional, small and dim (`--ink-dim`, about 40% opacity), top-centre
  or none. Don't put it in IG's UI zones.

## Voice & narration

- Tool: ElevenLabs. Voice `[TBD]` (pick a calm, low, slightly breathy narrator; male or
  female is fine, just keep it consistent).
- Suggested settings to start: Stability 0.45–0.55, Similarity 0.75, Style 0.15–0.3,
  Speaker boost on. Pace about 150–165 wpm.
- Write for the ear: short sentences, pauses (`...` or line breaks), contrast pairs.

## Tone of writing

- Second person ("you"), present tense, confident, no hype words.
- Pattern: **Situation → wrong intuition → twist → reframe → one-line takeaway**.
- End line should be quotable (it becomes the IG caption's first line).

## Music & sound

- Mood: slowed / reverb / ambient lo-fi instrumental, low and under the voice.
- Prefer adding trending music **in the Instagram app** (licensed there) instead of baking
  copyrighted tracks into the MP4. If you bake music in, use royalty-free only (see ASSETS.md).
- SFX: soft UI ticks, whooshes, clock ticks, cash-register "ding", door creak, all subtle.

## Post template

```
<Quotable first line, taken from the script's last line>

<1–2 line expansion or question to drive comments>

#mindset #money #psychology #selfimprovement #[niche] (5–8 tags max)
```
Pinned comment: a question ("What's one thing you make look easy that took years?").
