"""
scripts/test_cc_direct.py
"""
import cv2
import numpy as np

def test():
    a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_2_raw_alpha.png', 0)
    print("Testing on raw_alpha:")
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats((a > 10).astype(np.uint8), connectivity=8)
    print("Num labels:", num_labels)
    for i in range(num_labels):
        print(f"Label {i}: area={stats[i, 4]}, bbox={stats[i, :4]}")

if __name__ == "__main__":
    test()
