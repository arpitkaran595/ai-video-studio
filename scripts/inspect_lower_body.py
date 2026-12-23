"""
scripts/inspect_lower_body.py — Inspect what is at Y=1200, 1300, 1400, 1500, 1600.
"""
import cv2
import numpy as np

def inspect():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
    
    print("=== ROW INSPECTION Y=1200 to 1600 ===")
    for y in [1200, 1300, 1400, 1500, 1600]:
        r_raw = raw_a[y]
        fg = np.where(r_raw > 128)[0]
        if len(fg) > 0:
            print(f"Y={y}: raw_a > 128 range: X from {fg.min()} to {fg.max()}")
        else:
            print(f"Y={y}: NO FOREGROUND in raw_a")

        # Let's inspect what is in this row:
        # Where are the hands, where is the jacket?
        # Let's print BGR at several points
        print(f"  X=300 BGR={list(orig[y, 300])}, X=500 BGR={list(orig[y, 500])}, X=700 BGR={list(orig[y, 700])}, X=900 BGR={list(orig[y, 900])}, X=1000 BGR={list(orig[y, 1000])}")

if __name__ == "__main__":
    inspect()
