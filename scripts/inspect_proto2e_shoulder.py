"""
scripts/inspect_proto2e_shoulder.py — Visual comparison of shoulder crops.
"""
import cv2
import numpy as np

def inspect():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    chk2d = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_4_cutout_checkerboard.jpg')
    proto2e = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/proto2e_f75_comp_chk.jpg')

    # Shoulder crop: Y in [680, 880], X in [780, 860]
    crop_orig = orig[680:880, 780:860]
    crop_2d = chk2d[680:880, 780:860]
    crop_2e = proto2e[680:880, 780:860]

    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/compare_shoulder_2d_vs_2e.png', np.hstack([crop_orig, crop_2d, crop_2e]))

    # Outer arm & chair crop: Y in [960, 1200], X in [880, 1060]
    crop_arm_orig = orig[960:1200, 880:1060]
    crop_arm_2d = chk2d[960:1200, 880:1060]
    crop_arm_2e = proto2e[960:1200, 880:1060]

    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/compare_arm_2d_vs_2e.png', np.hstack([crop_arm_orig, crop_arm_2d, crop_arm_2e]))

    print("Saved compare_shoulder_2d_vs_2e.png and compare_arm_2d_vs_2e.png.")

if __name__ == "__main__":
    inspect()
