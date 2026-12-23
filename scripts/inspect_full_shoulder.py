"""
scripts/inspect_full_shoulder.py — Visual inspection of shoulder in original camera frame.
"""
import cv2
import numpy as np

def inspect():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    # Let's save a series of crops:
    # 1. Full torso/shoulder: Y in [600, 1200], X in [600, 1080]
    crop1 = orig[600:1200, 600:1080]
    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_orig_torso_r.jpg', crop1)
    
    # Let's inspect what is in this region:
    # Where is the speaker's body, where is the sleeve, where is the chair?
    # Let's print out what the speaker is wearing:
    # The speaker is wearing a dark grey jacket/blazer.
    # What is the chair? The chair is an office mesh chair!
    # Does the chair have an armrest? Does the chair have a backrest?
    print("Saved crop_orig_torso_r.jpg")
    
    # Let's check where the speaker's right arm (viewer right) goes:
    # For each Y from 700 to 1200:
    # Find the maximum X that has blazer color!
    # What is the blazer color in the center of the arm?
    # At X=750 (inside body), what is the color across all Y?
    for y in range(700, 1200, 50):
        bgr_center = orig[y, 750]
        # Scan X from 750 outward to 1080 to see where the color changes:
        row = orig[y]
        print(f"Y={y}: X=750 BGR={list(bgr_center)}")
        # Let's find where the color changes significantly from the sleeve
        # Let's print whenever there's a big step or transition
        for x in range(760, 1080, 20):
            print(f"  X={x}: BGR={list(row[x])}")

if __name__ == "__main__":
    inspect()
