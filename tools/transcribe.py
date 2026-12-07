#!/usr/bin/env python3
"""transcribe.py — word-level transcript (faster-whisper) -> JSON + readable timeline. Local, no API.

    python3 tools/transcribe.py VIDEO --out projects/<id>/analysis/transcript [--model small.en]

Word times are a measuring ruler (+-50-100 ms), good for syncing graphics to speech; the TEXT may contain mishearings:
read it before building on it, and correct names/numbers by hand (record corrections in ledger.json).
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import dump_json

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--out", required=True); ap.add_argument("--model", default="small.en")
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device="cpu", compute_type="int8")
    import numpy as np, subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    audio = np.frombuffer(raw, np.float32)   # decode ourselves: avoids PyAV version mismatches
    segs, info = m.transcribe(audio, word_timestamps=True, vad_filter=True, beam_size=5)
    words, lines = [], []
    for s in segs:
        lines.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()})
        for w in s.words or []:
            words.append({"w": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2), "p": round(w.probability, 2)})
    os.makedirs(a.out, exist_ok=True)
    dump_json({"model": a.model, "language": info.language, "duration": round(len(audio) / 16000, 2), "segments": lines, "words": words}, os.path.join(a.out, "transcript.json"))
    with open(os.path.join(a.out, "transcript.md"), "w") as f:
        f.write(f"# Transcript ({a.model})\n\n")
        for l in lines: f.write(f"[{l['start']:6.2f}-{l['end']:6.2f}] {l['text']}\n")
        f.write("\n## Words\n" + " ".join(f"{w['w']}@{w['start']}" for w in words) + "\n")
    print(open(os.path.join(a.out, "transcript.md")).read())

if __name__ == "__main__":
    main()
