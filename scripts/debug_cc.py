"""
scripts/debug_cc.py
"""
import cv2
import numpy as np

def debug():
    a = cv2.imread('jobs/rough-cut-test-02/checkpoint2e_32frames/chk2e_frame_015_f75_3_refined_alpha.png', 0)
    ret, thresh = cv2.threshold(a, 128, 255, cv2.THRESH_BINARY)
    cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    print(f"Number of contours in saved alpha: {len(cnts)}")
    for i, c in enumerate(cnts):
        print(f"Contour {i}: area={cv2.contourArea(c)}, bbox={cv2.boundingRect(c)}")

if __name__ == "__main__":
    debug()
