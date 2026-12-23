"""
Inspects active caption states at the 14 audit timestamps
and analyzes the visual and technical implementation.
"""
import json
from pathlib import Path
import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TIMESTAMPS = [
    ("audit_01_opening.jpg", 0.60, "Opening captions ('I HAVE TO')"),
    ("audit_02_normal_dialogue.jpg", 2.00, "Normal dialogue ('HAPPENED WITH ME')"),
    ("audit_03_keyword_boyfriend.jpg", 3.35, "Keyword emphasis ('BOYFRIEND' pop)"),
    ("audit_04_keyword_fighting.jpg", 6.20, "Keyword emphasis ('FIGHTING')"),
    ("audit_05_fast_speech_time.jpg", 11.00, "Fast speech token ('AT 10 P .M.')"),
    ("audit_06_roommate_energy.jpg", 11.90, "Keyword emphasis ('ROOMMATE ENERGY')"),
    ("audit_07_mia_crystals.jpg", 14.30, "Normal dialogue ('CRYSTALS')"),
    ("audit_08_fire_opal_card.jpg", 15.65, "Fire Opal with Event 1 card active ('FIRE OPAL?')"),
    ("audit_09_venus_stone.jpg", 17.30, "Normal dialogue ('VENUS STONE')"),
    ("audit_10_tarot_store_card.jpg", 20.80, "Tarot Life Store with Event 2 card active ('TAROT LIFE STORE')"),
    ("audit_11_three_weeks.jpg", 28.50, "Fast speech dialogue ('THREE WEEKS')"),
    ("audit_12_date_night_card.jpg", 31.80, "Date Night with Event 3 card active ('DATE NIGHT')"),
    ("audit_13_color_shift_card.jpg", 37.80, "Color shift with Event 4 card active ('ORANGE TO GREEN')"),
    ("audit_14_final_cta.jpg", 41.80, "Final call to action ('FLAT PATCH')"),
]

with open(PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/karaoke_timing.json", "r", encoding="utf-8") as f:
    timing = json.load(f)

print("=" * 80)
print("AUDIT TIMESTAMPS VS TIMING MANIFEST ANALYSIS")
print("=" * 80)

audit_results = []

for filename, t, label in TIMESTAMPS:
    active_chunk = None
    for c in timing["chunks"]:
        if c["timeline_start"] <= t < c["timeline_end"]:
            active_chunk = c
            break

    active_sub = None
    if active_chunk:
        for sub in active_chunk["sub_intervals"]:
            if sub["interval_start"] <= t < sub["interval_end"]:
                active_sub = sub
                break

    # Read extracted full frame
    frame_path = PROJECT_ROOT / f"jobs/rough-cut-test-02/phase_5_2_karaoke/audit_screenshots/{filename}"
    frame = cv2.imread(str(frame_path))
    
    # Analyze caption strip: Y: 1470 to 1570, X: 100 to 980
    strip = frame[1470:1570, 100:980]
    # Check for yellow pixels in strip: R > 200, G > 180, B < 80
    yellow_mask = (strip[:, :, 2] > 200) & (strip[:, :, 1] > 180) & (strip[:, :, 0] < 80)
    yellow_px = np.sum(yellow_mask)

    # Check for white pixels in strip: R > 220, G > 220, B > 220
    white_mask = (strip[:, :, 2] > 220) & (strip[:, :, 1] > 220) & (strip[:, :, 0] > 220)
    white_px = np.sum(white_mask)

    # Check for black outline pixels in strip: R < 30, G < 30, B < 30
    black_mask = (strip[:, :, 2] < 30) & (strip[:, :, 1] < 30) & (strip[:, :, 0] < 30)
    black_px = np.sum(black_mask)

    # Check speaker face region (Y: 400 to 850, X: 450 to 650)
    face_roi = frame[400:850, 450:650]
    face_mean = np.mean(face_roi)

    # Check if any graphic card intersects caption zone (Y: 1470 to 1570)
    # Cards in events 1-4 are placed at negative space X in [35, 420] or [660, 1045], Y in [250, 950]
    
    result = {
        "filename": filename,
        "timestamp": t,
        "label": label,
        "chunk_id": active_chunk["id"] if active_chunk else "None",
        "chunk_text": active_chunk["text"] if active_chunk else "None",
        "active_word": active_sub["active_word_text"] if active_sub else "None",
        "is_keyword": active_sub["is_keyword"] if active_sub else False,
        "yellow_px": int(yellow_px),
        "white_px": int(white_px),
        "black_outline_px": int(black_px),
    }
    audit_results.append(result)
    print(f"t={t:.2f}s | {label}")
    print(f"   Chunk: '{result['chunk_text']}' | Active Word: '{result['active_word']}' (Keyword: {result['is_keyword']})")
    print(f"   Pixels: Yellow={yellow_px}, White={white_px}, Outline={black_px}")

print("\nCompleted detailed audit analysis.")
