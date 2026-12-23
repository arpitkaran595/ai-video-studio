"""
scripts/test_cc_on_refined.py
"""
import cv2
import numpy as np

def test():
    for f_idx, f_name in [(0, "f60"), (15, "f75"), (31, "f91")]:
        a = cv2.imread(f"jobs/rough-cut-test-02/checkpoint2e_32frames/chk2e_frame_{f_idx:03d}_{f_name}_3_refined_alpha.png", 0)
        n, lbl, stats, _ = cv2.connectedComponentsWithStats((a > 10).astype(np.uint8))
        print(f"\nFrame {f_name}: Num labels on refined alpha = {n}")
        for i in range(n):
            print(f"  Label {i}: area={stats[i, 4]}, bbox={stats[i, :4]}")

if __name__ == "__main__":
    test()
