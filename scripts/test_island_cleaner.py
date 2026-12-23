"""
scripts/test_island_cleaner.py — Test exact island removal logic.
"""
import cv2
import numpy as np

def test():
    for f_name in ["f60", "f75", "f91"]:
        a = cv2.imread(f"jobs/rough-cut-test-02/checkpoint2d_32frames/proto2e_{f_name}_refined_alpha.png", cv2.IMREAD_GRAYSCALE)
        n, lbl, stats, _ = cv2.connectedComponentsWithStats((a > 10).astype(np.uint8), connectivity=8)
        print(f"\nFrame {f_name}: Total components = {n}")
        main_l = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        
        # Only keep components with area >= 500 (the main body has area ~ 1,100,000)
        a_clean = np.zeros_like(a)
        for label_i in range(1, n):
            area = stats[label_i, cv2.CC_STAT_AREA]
            if area >= 500:
                a_clean[lbl == label_i] = a[lbl == label_i]
            else:
                bx, by, bw, bh = stats[label_i, :4]
                print(f"  Removed island label {label_i}: area={area}, box=({bx}, {by}, {bw}, {bh})")

        _, thresh = cv2.threshold(a_clean, 10, 255, cv2.THRESH_BINARY)
        cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        print(f"  Cleaned external contours (area >= 10): {len(cnts)}")

if __name__ == "__main__":
    test()
