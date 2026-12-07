# Style Guide: "Monochrome Glow Line-Art Explainer"

## 1. Canvas

- **1080 × 1920**, 9:16, **30 fps** (60 fps is optional for very smooth counters).
- Background `--bg` with a soft radial vignette toward `--bg-deep` at the edges.
- Optional very subtle film grain (2–3% opacity) to stop gradient banding after IG compression.

### Layout zones (y measured from the top, in px)

```
  0 ┌──────────────────────────┐
    │ IG top UI: keep empty    │  0–220
220 ├──────────────────────────┤
    │ HEADLINE ZONE            │  220–560   big number / timer + small uppercase label
560 ├──────────────────────────┤
    │                          │
    │ STAGE (main action)      │  560–1250  figures, props, spotlight, door, safe…
    │                          │
1250├──────────────────────────┤
    │ PILL LABEL               │  1250–1360 white pill, uppercase verdict ("FEELS FAIR")
    │ CAPTION LINE             │  1370–1500 word-by-word caption, italic serif emphasis
1500├──────────────────────────┤
    │ IG bottom UI: keep empty │  1500–1920 (username, caption, audio row)
    └──────────────────────────┘
  Side margins: 90 px left, 160 px right (IG like/comment/share buttons sit on the right)
```

## 2. Visual language

**Colour: read `docs/COLOR_SYSTEM.md` first.** Black / white / grey base. White glows strongly,
grey glows a little, black and faint grey never glow. Red only when the script calls for it
(one red thing per scene, always glowing). Other colours are rare, earned exceptions.

| Element | Spec |
|---|---|
| **Line art** | White (`--ink`) strokes, 4–6 px, round caps/joins. Outlines, not filled shapes, except figures (filled white). |
| **Glow** | Three levels. White focal elements: `--glow-filter` (lights: `--glow-filter-strong`). Grey support elements: `--glow-filter-grey` (a soft halo). Faint grey and black: no glow. Red elements: `--glow-filter-red`. Lights glow more than objects. |
| **Figures (pictograms)** | Faceless: a circle head + rounded capsule body, filled `--ink` (active, strong glow) or `--ink-dim` (passive, soft grey glow, slightly out of focus). No faces, hands are simple strokes. A dark ellipse under the feet and a faded floor reflection. Show emotion through pose, tilt, props, sweat drops, "!" or "?" bubbles. |
| **Props** | Simple monoline icons: door, safe/vault, clock, price tag, briefcase, phone, laptop, money stack, toolbox, chart, ladder, house, chair, easel/board. |
| **Lighting** | One key light per scene: a spotlight cone (from a pendant lamp or a watching "eye"), light spilling from a door, or a glowing object. Slow floating dust specks inside the cone. Everything else falls off into darkness. This is what makes it look "cinematic minimal". For the one alarm moment of a video the cone may turn red (`--red-cone`). |
| **Depth** | Dashed floor line or perspective lines in `--ink-faint`; background props dimmer, smaller and slightly blurred (depth of field). |
| **Price tags** | White tag with a hole and string, dark bold text (`$100`), tiny uppercase sub-label ("SAME PRICE"). They pop in with a small rotation wobble. |
| **Thought / status bubbles** | Small rounded rectangles with a 1–2 word UPPERCASE label, stacked (e.g. "SORRY / ALMOST / SORRY"). |
| **Check / alert icons** | Small circle above a figure: ✓ (approval), ! (shock), ? (confusion), all monoline. |

## 3. Typography on screen

- **Headline number/timer:** Inter 700, about 150–180 px, tabular numbers, centred, `--ink-soft`
  (light grey) with the soft grey glow. Turns red only if the number itself is the red idea.
  Counts up or down live (e.g. `2:00` → `1:01:08`).
- **Sub-label:** Inter 500, 26–30 px, UPPERCASE, tracking 0.25em, `--ink-soft`.
- **Pill label:** white rounded pill (radius 999), padding 18×44 px, Inter 700, 34–40 px,
  UPPERCASE, tracking 0.12em, text `--bg`. One verdict per beat.
- **Caption line:** Inter 600, 52–60 px, `--ink`, centred, at most about 4 words visible.
  Emphasis words in **Instrument Serif Italic**, same size or +10%.

## 4. Captions (burned in)

- Word-by-word reveal synced to VO timestamps. The phrase's upcoming words can wait as dim grey,
  blurred ghosts (`.word.upcoming`); each word focuses in (blur 3 px → 0, grey → white,
  rise 8 px) in about 120 ms when it is spoken.
- Show a phrase of 2–5 words; clear it on punctuation or at a 1.6 s max hold.
- Emphasis words (marked `*like this*` in the script) use the serif italic. They can be
  slightly brighter or use `--accent`.
- The pill label and the caption are **different layers**: the pill is the scene's *verdict*
  and stays for the beat; the caption is the *spoken words* and changes constantly.
- Captions never overlap the focal object. Move the stage up if needed.

## 5. Motion rules

- **Easing:** `power2.out` / `power3.out` for entrances, `power2.inOut` for moves,
  `back.out(1.6)` only for pop-ins (tags, icons, bubbles). No linear motion except counters.
- **Timing:** entrances 0.35–0.6 s, scene transitions 0.4–0.7 s, nothing static for more
  than about 1.5 s (add a slow push-in, breathing glow or idle sway).
- **Camera:** slow continuous push-in (scale 1.00 → 1.04 over the scene) for life.
  Occasional quick zoom to a detail on a key word.
- **Transitions:** prefer match cuts and morphs (door → safe, timer → price tag),
  light-off/light-on (fade to black through the spotlight), or a quick slide.
  No flashy wipes, glitches or spins.
- **Counters:** numbers tick in real time or fast-forward with motion blur on digits.
- **Line draw-on:** props draw on with stroke-dashoffset (0.5–0.8 s), then glow fades up.
- **Emotion beats:** sweat drops, a figure shaking or slumping, a bubble pop, a light flicker.
- **Sync:** every visual change lands on a word (±2 frames). Big reveals land on the
  stressed word.

## 6. Scene grammar (reusable patterns)

1. **Counter + stage**: big timer/number on top, an action below that explains it.
2. **Comparison / split**: same scene twice (left/right or before/after) with a different
   verdict pill.
3. **Price reveal**: a tag pops beside an object or figure, then the verdict pill.
4. **Spotlight on object**: a single glowing object (safe, trophy, phone) on a pedestal or easel, with a figure pointing.
5. **Time skip**: counter jumps ("10 YEARS OF PRACTICE"), figure ages/repeats, ghost trails.
6. **Crowd vs one**: many dim figures, one bright figure.
7. **Stack / ladder**: progress visualised as building blocks or steps.
8. **Final line card**: stage fades, one quote line in caption type plus serif emphasis, hold 1.5–2 s.

## 7. Video structure (30–75 s)

| Part | Time | Purpose |
|---|---|---|
| Hook | 0–3 s | A concrete, surprising situation on screen immediately (no logo intro) |
| Setup | 3–15 s | Show the "obvious" intuition |
| Twist | 15–35 s | Flip it: same thing, different framing → different verdict |
| Reframe | 35–55 s | The deeper principle, with a new visual metaphor |
| Takeaway | last 3–5 s | One quotable line on a final card. A loop-friendly ending is a plus |

## 8. Don'ts

- No colour outside `docs/COLOR_SYSTEM.md`: red only when the script calls for it, one red thing
  per scene, other colours only as earned exceptions. No gradients on objects, no photos, no 3D,
  no emoji.
- No faces, no text paragraphs, no more than 2 text elements fighting for attention.
- No elements in the IG UI zones. No clutter: if in doubt, remove it.
