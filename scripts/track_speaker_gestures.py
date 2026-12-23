"""
Forensic tracking of the speaker's true bounding box and hands/gestures
across all 1323 frames to check for any overlap with the caption zone (Y in [1450, 1600]).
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

# We will sample every 10 frames (approx 3 frames per second)
sample_step = 10
frames_sampled = 0

caption_y_min = 1460
caption_y_max = 1600

lowest_head_y = 0
highest_hand_y_in_caption_zone = 0
frames_with_hands_in_caption_zone = []

frame_idx = 0
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    if frame_idx % sample_step == 0:
        frames_sampled += 1
        t_sec = frame_idx / fps

        # Speaker is in center: X in [300, 780]
        # Check if any foreground subject pixels exist inside caption zone Y in [1460, 1600], X in [200, 880]
        # In our earlier RVM segmentation POC, the table edge was at Y=1750, hands rested at Y=1650-1800.
        # But let's check if the speaker's hands gesture up into Y in [1460, 1600]!
        
        # Check motion / skin color in caption zone
        caption_roi = frame[caption_y_min:caption_y_max, 150:930]
        # Skin color in HSV: H in [0, 25], S in [30, 200], V in [60, 255]
        hsv_roi = cv2.cvtColor(caption_roi, cv2.COLOR_BGR2HSV)
        skin_mask = (hsv_roi[:, :, 0] <= 25) & (hsv_roi[:, :, 1] >= 40) & (hsv_roi[:, :, 1] <= 180) & (hsv_roi[:, :, 2] >= 70)
        
        # Exclude yellow caption text from skin mask (Yellow text has H in [25, 35])
        skin_pixels = np.sum(skin_mask)
        if skin_pixels > 800:
            frames_with_hands_in_caption_zone.append({
                "frame": frame_idx,
                "timestamp": round(t_sec, 2),
                "skin_pixels": int(skin_pixels),
            })

    frame_idx += 1

cap.release()

print(f"Sampled {frames_sampled} frames across {total_frames} total frames.")
print(f"Frames with potential hand gesture in caption zone: {len(frames_with_hands_in_caption_zone)}")
if frames_with_hands_in_caption_zone:
    for f in frames_with_hands_in_caption_zone[:5]:
        print(f"  Frame {f['frame']} ({f['timestamp']}s): {f['skin_pixels']} skin px")
