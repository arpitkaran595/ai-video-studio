"""
Continuous frame-by-frame tracking of the speaker's face, chin, and hands across all 1323 frames
to forensically evaluate spatial clearances and distinguish fixed bounding box assumptions
from continuous real-world tracking.
"""
import json
from pathlib import Path
import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VIDEO_PATH = PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/preview_karaoke_v1.mp4"

cap = cv2.VideoCapture(str(VIDEO_PATH))
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

sample_step = 6  # sample 5 times per second (approx 220 samples)

caption_top_y = 1480
caption_bottom_y = 1560

records = []

frame_idx = 0
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    if frame_idx % sample_step == 0:
        t_sec = frame_idx / fps
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Skin mask: H in [4, 16], S in [45, 150], V in [110, 240]
        skin = (hsv[:, :, 0] >= 4) & (hsv[:, :, 0] <= 16) & (hsv[:, :, 1] >= 45) & (hsv[:, :, 1] <= 150) & (hsv[:, :, 2] >= 110)
        
        # 1. Face region: Y in [300, 950], X in [400, 680]
        face_skin = skin.copy()
        face_skin[:300, :] = False
        face_skin[950:, :] = False
        face_skin[:, :400] = False
        face_skin[:, 680:] = False

        fy, fx = np.where(face_skin)
        if len(fy) > 500:
            face_top = int(np.min(fy))
            face_bottom = int(np.max(fy))  # Chin boundary
            face_left = int(np.min(fx))
            face_right = int(np.max(fx))
        else:
            face_top, face_bottom, face_left, face_right = None, None, None, None

        # 2. Hands region: Y in [1100, 1800], X in [250, 850]
        hand_skin = skin.copy()
        hand_skin[:1100, :] = False
        hand_skin[1800:, :] = False
        hand_skin[:, :250] = False
        hand_skin[:, 850:] = False

        hy, hx = np.where(hand_skin)
        if len(hy) > 300:
            hands_top = int(np.min(hy))
            hands_bottom = int(np.max(hy))
            hands_left = int(np.min(hx))
            hands_right = int(np.max(hx))
        else:
            hands_top, hands_bottom, hands_left, hands_right = None, None, None, None

        # Calculate clearances
        face_clearance = (caption_top_y - face_bottom) if face_bottom else None
        hand_clearance = (hands_top - caption_bottom_y) if hands_top else None

        records.append({
            "frame": frame_idx,
            "timestamp": round(t_sec, 2),
            "face_bbox": [face_left, face_top, face_right - face_left, face_bottom - face_top] if face_bottom else None,
            "chin_y": face_bottom,
            "face_clearance_px": face_clearance,
            "hands_bbox": [hands_left, hands_top, hands_right - hands_left, hands_bottom - hands_top] if hands_top else None,
            "hands_top_y": hands_top,
            "hand_clearance_to_caption_px": hand_clearance,
        })

    frame_idx += 1

cap.release()

valid_chins = [r["chin_y"] for r in records if r["chin_y"] is not None]
valid_face_clearances = [r["face_clearance_px"] for r in records if r["face_clearance_px"] is not None]
valid_hands_tops = [r["hands_top_y"] for r in records if r["hands_top_y"] is not None]

min_chin = min(valid_chins)
max_chin = max(valid_chins)
min_face_clearance = min(valid_face_clearances)
max_face_clearance = max(valid_face_clearances)
avg_face_clearance = sum(valid_face_clearances) / len(valid_face_clearances)

min_hand_top = min(valid_hands_tops) if valid_hands_tops else None
max_hand_top = max(valid_hands_tops) if valid_hands_tops else None

print("=" * 80)
print("CONTINUOUS FACE & HAND TRACKING AUDIT RESULTS")
print("=" * 80)
print(f"Sampled Frames: {len(records)} across {total_frames} frames ({total_frames/fps:.2f}s)")
print(f"Face Chin Y Range: {min_chin}px to {max_chin}px (Drift: {max_chin - min_chin}px)")
print(f"True Face Clearance (Chin to Caption Top Y=1480): Min={min_face_clearance}px, Max={max_face_clearance}px, Avg={avg_face_clearance:.1f}px")
if min_hand_top:
    print(f"Hands Top Y Range: {min_hand_top}px to {max_hand_top}px")
    print(f"Clearance from Hands to Caption Bottom (Y=1560): {min_hand_top - 1560}px")

out_file = PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/audit_screenshots/continuous_tracking_audit.json"
with open(out_file, "w", encoding="utf-8") as f:
    json.dump({
        "total_sampled_frames": len(records),
        "chin_y_min": min_chin,
        "chin_y_max": max_chin,
        "chin_drift_px": max_chin - min_chin,
        "face_clearance_min_px": min_face_clearance,
        "face_clearance_avg_px": round(avg_face_clearance, 1),
        "hands_top_y_min": min_hand_top,
        "hands_top_y_max": max_hand_top,
        "records_sample": records[:10],
    }, f, indent=2)
print(f"Saved audit data to: {out_file.name}")
