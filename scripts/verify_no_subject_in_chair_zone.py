"""
scripts/verify_no_subject_in_chair_zone.py
"""
import cv2
import numpy as np

def verify():
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)

    any_skin = 0
    total_frames = 32

    for i in range(total_frames):
        ret, frame = cap.read()
        if not ret:
            break
        
        # Check zone: Y in [950, 1350], X >= 980
        zone = frame[950:1350, 980:1080]
        b_ch, g_ch, r_ch = cv2.split(zone)
        hsv = cv2.cvtColor(zone, cv2.COLOR_BGR2HSV)
        H, S, V = cv2.split(hsv)

        # Skin check
        is_skin = (r_ch.astype(int) - b_ch.astype(int) >= 25) & (V >= 85) & (S >= 30)
        num_skin = np.sum(is_skin)
        if num_skin > 0:
            print(f"Frame {60+i}: Found {num_skin} skin pixels in zone!")
            any_skin += num_skin

    cap.release()
    print(f"Total skin pixels in zone across all 32 frames: {any_skin}")

if __name__ == "__main__":
    verify()
