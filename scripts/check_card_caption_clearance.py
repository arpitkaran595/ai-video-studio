"""
Forensically check spatial clearance between the 4 graphic cards and the caption text.
Event 1: Fire Opal (~13.5s - 16.5s)
Event 2: Tarot Deck (~20.0s - 22.5s)
Event 3: Date Night (~30.0s - 33.0s)
Event 4: Chromatic Macro (~36.5s - 39.5s)
"""
import cv2
import numpy as np
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VIDEO_PATH = PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/preview_karaoke_v1.mp4"

cap = cv2.VideoCapture(str(VIDEO_PATH))
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

events = [
    ("Event 1 (Fire Opal)", 15.65),
    ("Event 2 (Tarot Deck)", 20.80),
    ("Event 3 (Date Night)", 31.80),
    ("Event 4 (Chromatic Shift)", 37.80),
]

for ev_name, t_sec in events:
    f_idx = int(round(t_sec * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
    ret, frame = cap.read()
    if not ret:
        continue

    # Crop the transition zone: Y in [1350, 1600], full width X in [0, 1080]
    overlap_zone = frame[1350:1620, :]
    out_path = PROJECT_ROOT / f"jobs/rough-cut-test-02/phase_5_2_karaoke/audit_screenshots/overlap_{f_idx}_{t_sec:.1f}s.jpg"
    cv2.imwrite(str(out_path), overlap_zone)
    print(f"Saved {out_path.name} for {ev_name} at t={t_sec}s")

cap.release()
