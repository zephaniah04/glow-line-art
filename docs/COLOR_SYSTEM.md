# Colour System: "the light is the colour"

Decided by the owner on 2026-12-07. This overrides the "accent: TBD" option in older notes.

**Short version:** black, white and grey do almost all the work. White glows, grey glows a
little, black never glows. **Red** comes in only when the script needs it, and it glows too.
Any other colour is a rare exception the script has to earn.

---

## 1. The three base colours (about 95% of every frame)

| Role | Token | Hex | Glow | Used for |
|---|---|---|---|---|
| **Black**: the stage | `--bg` / `--bg-deep` | `#0A0A0B` / `#050506` | none | Background, vignette, darkness around the light. Never pure `#000` (it bands after IG compression). |
| **White**: the focus | `--ink` | `#F4F4F1` | **strong** (`--glow-filter`, lights use `--glow-filter-strong`) | The active figure, the hero object, light sources, the pill, the word being spoken. One white focal point per frame. |
| **Grey**: the support | `--ink-soft` / `--ink-dim` | `#BDBDB8` / `#6B6B68` | **soft** (`--glow-filter-grey`) | Headline numbers, sub-labels, passive or "other" figures, background props, upcoming caption words, the crowd. Lit, but not the focus. |
| **Faint grey**: the room | `--ink-faint` | `#2A2A2C` | none | Floor line, grids, perspective lines, ghosts, far-away props. |

Glow ladder: **white glows strongly → grey glows a little → faint grey and black never glow.**
Brightness and glow carry the hierarchy: the brighter and more glowing something is, the more
it matters right now. When the focus moves, white and grey swap (the old focus dims to grey,
the new one brightens to white).

## 2. Red: the script-driven accent

| Token | Value | Use |
|---|---|---|
| `--red` | `#FF4D3D` | Red strokes, fills, text |
| `--red-dim` | `#8A2A22` | Red that is fading out, or passive red |
| `--red-glow` | `rgba(255, 77, 61, 0.60)` | Red glow halo (`--glow-filter-red`) |
| `--red-cone` | `rgba(255, 77, 61, 0.12)` | A red spotlight cone / alarm light spill |

**When red is allowed** (the meaning of the line asks for it):
danger, warning, alarm, loss, debt, a mistake, "wrong", pain, a lie, a trap, a deadline,
a price that hurts, "stop", the bad habit or the villain idea of the story, a number going down.

**Rules for red:**
1. **Earned, not decorative.** If the script has no red moment, the video stays fully monochrome.
   Most beats are mono; plan for red in roughly 0 to 3 beats per video.
2. **One red thing per scene**: a tag, a number, an icon, a single figure or one light. Never two.
3. **Red glows.** Always use `--glow-filter-red` (a red thing without glow looks pasted on).
4. **It lands on the word.** Red appears on the stressed word (±2 frames) and leaves when the beat
   ends (fade back to white/grey, or the light switches off).
5. **Captions stay white.** A caption emphasis word may turn red only when that word *is* the red
   idea (e.g. "*debt*"), and then the on-screen red object must be the same idea.
6. **Pills stay white** by default. A red-outlined or red pill is allowed for the single strongest
   warning verdict of the video ("THIS IS THE TRAP").
7. **Red light** (a red cone or red spill from a door) is the strongest use. Keep it for the
   one alarm moment of the video.

## 3. Other colours: rare exceptions

Only when the script names something whose colour *is* the point, and only for one element:

| Colour | Example of a valid reason | Suggested value |
|---|---|---|
| Green | growth, profit, "approved", a graph going up | `#5BE37D` |
| Gold / amber | reward, trophy, a win, warm memory | `#FFB547` |
| Blue | calm, cold, night, a screen's light | `#5AA9FF` |

Same rules as red: one element, it glows, it comes in on its word and leaves after the beat.
Never mix two accent colours in one scene. If in doubt, stay monochrome.

## 4. How colour gets decided for a video

1. **Owner (optional):** in the script, list any colour you want under `## Colour cues`
   (see `docs/SCRIPT_TEMPLATE.md`), e.g. `- red: "debt" → the debt counter turns red`.
2. **Claude:** in the beat sheet, fill the **Colour** column for every beat:
   `mono` (default), `red: <element>, <why>`, or `<colour> <hex>: <element>, <why>`.
   Propose red only where section 2 says it is allowed.
3. **Owner approves** the beat sheet, colour included, before anything is built.
4. **Build:** use the tokens and classes in `brand/tokens.css` (`.glow-grey`, `.is-red`,
   `--glow-filter-red`, …). Never hard-code a colour.
5. **QA:** check the colour beats on the snapshots: one red thing per scene, glowing, on its word.

## 5. Quick examples

| Line | Colour call |
|---|---|
| "Your first ten thousand takes years." | `mono`: grey counter, white figure pushing a boulder |
| "Every month, the interest eats a little more." | `red: interest number`: the number ticks up and glows red |
| "That one mistake cost him everything." | `red: light`: the spotlight turns red on "everything", then switches off |
| "And slowly, the line starts going up." | `green #5BE37D: the graph line`: only the line, on "up" |
| "It feels *impossible*." | `mono`: emphasis via serif italic and white glow, no colour needed |
