# Assets: what's used and where it comes from

The style is ~95% **made in code** (SVG/CSS), so very few external assets are needed.

| Asset | Source | How | License notes |
|---|---|---|---|
| Figures (pictograms) | Built in code | `components/Figure`: circle + capsule SVG, poses as variants | Ours |
| Props / icons (door, safe, clock, tag, briefcase…) | Built in code first. If needed, base them on **Lucide** / **Tabler Icons** / **Phosphor** outlines, then restyle (thicker stroke, glow) | SVG | Lucide ISC, Tabler MIT, Phosphor MIT: free for commercial use |
| Spotlight / light cones / vignette | Built in code | CSS radial/conic gradients + blur | Ours |
| Fonts | Google Fonts: **Inter**, **Instrument Serif** | Download into `brand/fonts/` or load in composition | SIL OFL: free, commercial OK |
| Narration | **ElevenLabs** | Export MP3/WAV into `audio/vo/NNN.mp3`. If possible also export timestamps (the "with timestamps" API / alignment) → `NNN.timestamps.json` | Needs a paid plan for commercial use |
| Word timing (fallback) | Whisper via `hyperframes transcribe` | Run on the VO file | — |
| Sound effects | ElevenLabs Sound Effects, **Freesound.org** (CC0 only), **Pixabay** SFX, **Mixkit** | `audio/sfx/` with a `SOURCES.md` line per file | Keep the license per file. Avoid CC-BY-NC |
| Music bed | Prefer **adding in the IG app**. Otherwise Pixabay Music, YouTube Audio Library, Uppbeat (free tier with credit), Epidemic/Artlist (paid) | `audio/music/` | Never bake in copyrighted songs or "slowed + reverb" rips |
| Logo / profile pic | Made in code (SVG) | `brand/logo.svg` | Ours |
| Reference video | The owner's saved reference | `reference/` | **Study only, never publish or reuse frames** |

## SFX starter list (gather once, reuse forever)

- `tick.wav`: soft UI tick (for counters / word pops)
- `pop.wav`: bubble/tag pop
- `whoosh-soft.wav`: transitions
- `clock-tick-loop.wav`: time passing
- `cash-ding.wav`: price reveal
- `door-creak.wav`, `door-click.wav`
- `riser-short.wav`: before a twist
- `low-hit.wav`: on the takeaway line
- `room-tone.wav`: very low ambience under everything

Mix: VO at -14 LUFS integrated (IG normalises around there). Music ducked to about -28 LUFS
under the voice. SFX subtle, -24 to -18.

## Components to build (the reusable library)

`Stage` (bg + vignette + grain + floor), `Spotlight`, `Figure` (poses: stand, point, sit,
slump, work, celebrate, shrug), `Timer/Counter`, `SubLabel`, `PillLabel`, `CaptionTrack`,
`PriceTag`, `Bubble`, `StatusIcon` (✓ ! ?), `Door`, `Safe`, `Easel`, `Clock`, `Briefcase`,
`MoneyStack`, `Laptop`, `Phone`, `Ladder`, `Chart`, `QuoteCard`, `Transition` (light-off, match-cut).
