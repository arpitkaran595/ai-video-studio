"""
Tracks the speaker's face frame-by-frame using OpenCV Haar Cascade / contour tracking
to distinguish fixed safe-zone validation from real continuous face tracking.
"""
import json
from pathlib import Path
import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VIDEO_PATH = PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/preview_karaoke_v1.mp4"

# Use OpenCV built-in frontal face cascade
cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(cascade_path)

cap = cv2.VideoCapture(str(VIDEO_PATH))
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

frame_idx = 0
sample_step = 5  # sample every 5 frames (~6 fps)

face_records = []
caption_baseline_y = 1560
caption_top_est = 1480

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    if frame_idx % sample_step == 0:
        t_sec = frame_idx / fps
        # Search for face in upper center: Y in [300, 1100], X in [350, 750]
        search_roi = frame[300:1100, 350:750]
        gray_roi = cv2.cvtColor(search_roi, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray_roi, scaleFactor=1.1, minNeighbors=5, minSize=(120, 120))

        if len(faces) > 0:
            # Pick largest face
            largest = max(faces, key=lambda b: b[2] * b[3])
            fx, fy, fw, fh = largest
            # Convert to full frame coords
            abs_x = 350 + fx
            abs_y = 300 + fy
            chin_y = abs_y + fh  # bottom of detected face
            
            # True clearance from chin to caption top
            true_clearance = caption_top_est - chin_y
            face_records.append({
                "frame": frame_idx,
                "timestamp": round(t_sec, 2),
                "face_bbox": [int(abs_x), int(abs_y), int(fw), int(fh)],
                "chin_y": int(chin_y),
                "true_clearance_px": int(true_clearance),
            })

    frame_idx += 1

cap.release()

print(f"Face tracking completed: detected face in {len(face_records)} sampled frames.")
if face_records:
    chins = [r["chin_y"] for r in face_records]
    clearances = [r["true_clearance_px"] for r in face_records]
    min_chin = min(chins)
    max_chin = max(chins)
    min_clearance = min(clearances)
    avg_clearance = sum(clearances) / len(clearances)
    print(f"Chin Y range: {min_chin}px to {max_chin}px (drift = {max_chin - min_chin}px)")
    print(f"True minimum clearance from chin to caption top: {min_clearance}px (avg: {avg_clearance:.1f}px)")

    # Save tracking results
    out_json = PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/audit_screenshots/face_tracking_continuous.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({
            "sampled_frames_count": len(face_records),
            "chin_y_min": min_chin,
            "chin_y_max": max_chin,
            "chin_vertical_drift_px": max_chin - min_chin,
            "true_clearance_min_px": min_clearance,
            "true_clearance_avg_px": round(avg_clearance, 1),
            "tracking_records": face_records,
        }, f, indent=2)
    print(f"Saved face tracking data to {out_json.name}")
