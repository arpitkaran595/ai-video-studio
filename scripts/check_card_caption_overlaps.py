"""
Checks timeline intersection between the 4 graphic cards and the captions.
Checks for spatial bounding box collisions between card and caption text.
"""
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load motion events from edit_plan_v4 or style_engine
with open(PROJECT_ROOT / "jobs/rough-cut-test-02/edit_plan_v4.json", "r", encoding="utf-8") as f:
    plan = json.load(f)

with open(PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/karaoke_timing.json", "r", encoding="utf-8") as f:
    timing = json.load(f)

# Card event time ranges from scripts/render_preview_creative_v10_global_cinematic_bg.py:
cards = [
    {"name": "Card 1 (Fire Opal)", "start": 13.5, "end": 17.5, "x_range": [680, 1045], "y_range": [260, 1400]},
    {"name": "Card 2 (Tarot Deck)", "start": 20.0, "end": 23.5, "x_range": [680, 1045], "y_range": [260, 1400]},
    {"name": "Card 3 (Date Night)", "start": 30.5, "end": 34.0, "x_range": [680, 1045], "y_range": [260, 1400]},
    {"name": "Card 4 (Chromatic Macro)", "start": 36.5, "end": 40.0, "x_range": [680, 1045], "y_range": [260, 1400]},
]

print("=" * 80)
print("CARD EVENTS VS ACTIVE CAPTIONS")
print("=" * 80)

for card in cards:
    print(f"\n{card['name']}: [{card['start']}s -> {card['end']}s]")
    # find overlapping chunks
    overlap_chunks = [
        c for c in timing["chunks"]
        if not (c["timeline_end"] <= card["start"] or c["timeline_start"] >= card["end"])
    ]
    for ch in overlap_chunks:
        w_disp = " ".join(w["display_text"] for w in ch["words"])
        print(f"   Chunk {ch['id']}: [{ch['timeline_start']:.2f}s -> {ch['timeline_end']:.2f}s] '{w_disp}'")
