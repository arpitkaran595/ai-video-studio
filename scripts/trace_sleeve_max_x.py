"""
scripts/trace_sleeve_max_x.py — Trace sleeve max X across all 32 frames.
"""
import cv2
import numpy as np

def trace():
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)

    # For each Y from 950 to 1350:
    # Where is the gap between sleeve and chair?
    # Between sleeve and chair, there is ALWAYS a wall gap where:
    # gray > 115, V > 120, S <= 30
    # Let's verify that the wall gap is ALWAYS present between sleeve and chair!
    gap_presence = []

    for i in range(32):
        ret, frame = cap.read()
        if not ret:
            break
        f_idx = 60 + i
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        V = hsv[:, :, 2]
        S = hsv[:, :, 1]

        # For row Y=1050, 1100, 1150:
        # Check if there is a gap where V > 120 and S <= 30 in X in [950, 1010]
        gaps_found = True
        for y in [1020, 1050, 1080, 1100, 1150]:
            slice_v = V[y, 950:1010]
            slice_s = S[y, 950:1010]
            is_gap = (slice_v > 120) & (slice_s <= 35)
            if not np.any(is_gap):
                gaps_found = False
                print(f"Frame {f_idx}: No gap found at Y={y}!")
        gap_presence.append(gaps_found)

    cap.release()
    print(f"All 32 frames have the wall gap between sleeve and chair: {all(gap_presence)}")

if __name__ == "__main__":
    trace()
