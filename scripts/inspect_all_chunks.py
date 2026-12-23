"""
Inspects all 56 chunks in detail for formatting, punctuation, spacing, and line breaks.
"""
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

with open(PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/karaoke_timing.json", "r", encoding="utf-8") as f:
    timing = json.load(f)

print(f"Total chunks: {len(timing['chunks'])}")
for c in timing["chunks"]:
    words_disp = [w["display_text"] for w in c["words"]]
    line = " ".join(words_disp)
    kws = [w["display_text"] for w in c["words"] if w["is_keyword"]]
    print(f"{c['id']}: [{c['timeline_start']:.3f} -> {c['timeline_end']:.3f}] (dur={c['timeline_end']-c['timeline_start']:.2f}s, words={len(c['words'])}) '{line}' | KWs: {kws}")
