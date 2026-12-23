"""
scripts/inspect_shoulder_anatomy.py — Inspect what is subject vs chair vs background at the shoulder.
"""
import cv2
import numpy as np

def inspect():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
    
    # Let's save a zoomed in crop of the shoulder region from the original video
    # and from raw_alpha, and from the composite!
    # Shoulder on viewer right: Y in [600, 1000], X in [700, 950]
    crop_orig = orig[600:1000, 700:950]
    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/diag_shoulder_orig.png', crop_orig)

    # Let's see what is at Y=650, 700, 750, 800, 850, 900
    # In the original image, where does the shoulder fabric end?
    # What color is the blazer fabric at the shoulder?
    # What color is the chair behind the shoulder?
    # What color is the wall?
    hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
    H, S, V = cv2.split(hsv)
    
    print("=== SHOULDER FABRIC vs CHAIR vs WALL ===")
    for y in range(650, 950, 25):
        # Scan X from 750 to 920
        print(f"\n--- Y={y} ---")
        row_bgr = orig[y]
        row_v = V[y]
        row_s = S[y]
        row_raw = raw_a[y]
        
        # Print transitions along this row
        for x in range(760, 900, 10):
            print(f"X={x}: BGR={list(row_bgr[x])}, V={row_v[x]}, S={row_s[x]}, raw_a={row_raw[x]}")

if __name__ == "__main__":
    inspect()
