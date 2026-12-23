"""
scripts/inspect_arm_vs_chair.py — Inspect arm vs chair boundary in original frame.
"""
import cv2
import numpy as np

def inspect():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    # Let's save high-resolution crops of:
    # 1. Shoulder boundary: Y in [680, 880], X in [780, 860]
    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_shoulder_boundary.png', orig[680:880, 780:860])
    
    # 2. Outer arm & chair: Y in [900, 1200], X in [850, 1080]
    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_outer_arm_chair.png', orig[900:1200, 850:1080])

    # Let's inspect the gradient and edges across Y from 900 to 1200
    # Where is the gap or contour between arm and chair?
    # In video frames, does the person's arm move while the chair stays still?
    # YES! The person is talking and gesturing, while the chair is static!
    # Let's compare Frame 60 vs Frame 75 vs Frame 91 in this region!
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)
    ret, f60 = cap.read()
    cap.set(cv2.CAP_PROP_POS_FRAMES, 75)
    ret, f75 = cap.read()
    cap.set(cv2.CAP_PROP_POS_FRAMES, 91)
    ret, f91 = cap.read()
    cap.release()

    # Temporal difference between f60, f75, f91:
    diff_60_75 = np.abs(f75.astype(float) - f60.astype(float))
    diff_75_91 = np.abs(f91.astype(float) - f75.astype(float))
    
    # Let's check mean motion in outer arm & chair region:
    # Y in [900, 1200], X in [850, 1080]
    motion_slice_1 = diff_60_75[900:1200, 850:1080]
    motion_slice_2 = diff_75_91[900:1200, 850:1080]
    
    print("Motion in outer arm/chair region:")
    # For columns X from 850 to 1080:
    for x_offset, x_val in enumerate(range(850, 1080, 15)):
        col_motion_1 = np.mean(motion_slice_1[:, x_val-850:x_val-850+15])
        col_motion_2 = np.mean(motion_slice_2[:, x_val-850:x_val-850+15])
        print(f"X in [{x_val}, {x_val+15}]: motion_f60_to_f75={col_motion_1:.2f}, motion_f75_to_f91={col_motion_2:.2f}")

if __name__ == "__main__":
    inspect()
