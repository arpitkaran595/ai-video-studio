"""
scripts/test_largest_component.py — Test if largest CC contains 100% of person.
"""
import cv2
import numpy as np

def test():
    for f_idx, f_name in [(0, "f60"), (15, "f75"), (31, "f91")]:
        a = cv2.imread(f"jobs/rough-cut-test-02/checkpoint2e_32frames/chk2e_frame_{f_idx:03d}_{f_name}_3_refined_alpha.png", 0)
        n, lbl, stats, _ = cv2.connectedComponentsWithStats((a > 10).astype(np.uint8))
        main_l = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        
        main_mask = (lbl == main_l)
        main_area = stats[main_l, cv2.CC_STAT_AREA]
        
        # Check bounding box of main component:
        bx, by, bw, bh = stats[main_l, :4]
        print(f"Frame {f_name}: Main component area = {main_area}, bbox = ({bx}, {by}, {bw}, {bh})")

if __name__ == "__main__":
    test()
