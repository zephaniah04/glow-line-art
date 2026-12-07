# plan.json (ours; simplified from ReelMimic CONTRACT.md)

```json
{
  "version": 1, "title": "", "logline": "",
  "format": { "width": 1080, "height": 1920, "fps": 30, "duration_s": 20 },
  "music": { "source": "user|none", "file": "inputs/song.mp3", "bpm": 120, "offset_s": 0 },
  "look": { "palette": ["#101820", "#FEE715"], "type": "grotesk bold, caps", "texture": "grain 4%", "color_arc": "dark -> accent flash -> light" },
  "borrowed_from_reference": ["transition vocabulary: push-left + white flash", "text slams from below, back.out(1.6), 9 frames"],
  "motion_specs": { "text_in": { "ease": "back.out(1.6)", "bezier": "cubic-bezier(.34,1.56,.64,1)", "frames": 9, "from": "reference analysis/ledger T4 (measured)" } },
  "shots": [
    { "id": "S1", "start_s": 0, "end_s": 1.8, "start_f": 0, "end_f": 54,
      "summary": "", "action": "dated by time: what moves, direction, ease, frames",
      "ref_shot": 2, "ref_what": "ref #2: headline slams in on beat 1",
      "transition_in": "hard_cut", "transition_out": "push_left (current)",
      "text": [{ "text": "", "at_s": [0.3, 1.6] }], "hero": false }
  ],
  "peaks": [{ "id": "P1", "ref_peak": "analysis/bursts/peak_12.40s_drop.png", "shots": ["S6"], "build_s": [10, 11.6], "breath_s": [11.6, 12.0], "hit_s": 12.0, "hold_s": 1.2, "techniques": [], "ours_vs_ref": "" }],
  "required_inputs": [{ "id": "logo", "label": "your logo (SVG/PNG)", "why": "end card" }],
  "open_questions": [], "changelog": ["v1 initial"]
}
```
Rules: every shot has `ref_shot` + `ref_what`; match reference shots/second, stills share, transition set within +-30% or write why not; hero shots are described to frame level (anticipation, hit, hold); bump `version` and add a `changelog` line on every revision; things only the user can give go in `required_inputs` (not skippable defects).
