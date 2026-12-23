"""
Extracts full 1080x1920 audit screenshots and performs forensic visual analysis
for Phase 5.2B Visual Audit.
"""
import json
from pathlib import Path
import sys

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

VIDEO_PATH = PROJECT_ROOT / "jobs" / "rough-cut-test-02" / "phase_5_2_karaoke" / "preview_karaoke_v1.mp4"
AUDIT_DIR = PROJECT_ROOT / "jobs" / "rough-cut-test-02" / "phase_5_2_karaoke" / "audit_screenshots"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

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

cap = cv2.VideoCapture(str(VIDEO_PATH))
if not cap.isOpened():
    raise RuntimeError(f"Could not open video {VIDEO_PATH}")

fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
print(f"Loaded video: {total_frames} frames @ {fps} fps ({total_frames/fps:.2f}s)")

audit_data = []

for filename, t_sec, label in TIMESTAMPS:
    frame_idx = min(total_frames - 1, int(round(t_sec * fps)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ret, frame = cap.read()
    if not ret:
        print(f"Failed to read frame at {t_sec}s")
        continue

    # Save full 1080x1920
    full_path = AUDIT_DIR / filename
    cv2.imwrite(str(full_path), frame)

    # Save caption crop (Y: 1300 to 1700, X: 40 to 1040)
    caption_crop = frame[1300:1700, 40:1040]
    crop_path = AUDIT_DIR / f"crop_{filename}"
    cv2.imwrite(str(crop_path), caption_crop)

    # Save speaker face crop (Y: 350 to 950, X: 400 to 680)
    face_crop = frame[350:950, 400:680]
    face_path = AUDIT_DIR / f"face_{filename}"
    cv2.imwrite(str(face_path), face_crop)

    # Measure luminance and text contrast
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    caption_roi = gray[1380:1580, 100:980]
    
    # White text pixels (luminance > 220)
    white_pixels = np.sum(caption_roi > 220)
    # Yellow text pixels in BGR (high R, high G, low B: R > 200, G > 180, B < 80)
    bgr_roi = frame[1380:1580, 100:980]
    yellow_mask = (bgr_roi[:, :, 2] > 200) & (bgr_roi[:, :, 1] > 180) & (bgr_roi[:, :, 0] < 80)
    yellow_pixels = np.sum(yellow_mask)

    # Ambient background around caption (outside text outline)
    bg_sample = gray[1600:1680, 200:880]
    avg_bg_lum = float(np.mean(bg_sample))

    audit_data.append({
        "filename": filename,
        "crop_filename": f"crop_{filename}",
        "face_filename": f"face_{filename}",
        "timestamp": t_sec,
        "frame_index": frame_idx,
        "label": label,
        "white_pixel_count": int(white_pixels),
        "yellow_pixel_count": int(yellow_pixels),
        "avg_bg_luminance": round(avg_bg_lum, 1),
    })
    print(f"Extracted {filename} at {t_sec}s ({label}): bg_lum={avg_bg_lum:.1f}, yellow_px={yellow_pixels}")

cap.release()

with open(AUDIT_DIR / "audit_measurements.json", "w", encoding="utf-8") as f:
    json.dump(audit_data, f, indent=2)

print("\nAll audit screenshots extracted to:", AUDIT_DIR)
