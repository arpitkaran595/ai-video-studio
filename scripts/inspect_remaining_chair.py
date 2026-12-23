import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha_clean = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/test_cutout_f75.png', cv2.IMREAD_UNCHANGED)[:, :, 3]

# Where are remaining non-zero alpha pixels in x < 280, y in [850, 1300]?
rem_y, rem_x = np.where((alpha_clean > 50) & (np.arange(1920)[:, None] >= 850) & (np.arange(1920)[:, None] <= 1300) & (np.arange(1080)[None, :] < 280))

print(f"Remaining pixels: {len(rem_y)}")
if len(rem_y) > 0:
    print(f"Remaining pixels X range: [{np.min(rem_x)}, {np.max(rem_x)}], Y range: [{np.min(rem_y)}, {np.max(rem_y)}]")
    # Sample their BGR values:
    bgrs = orig[rem_y, rem_x]
    print("Mean BGR of remaining pixels:", np.mean(bgrs, axis=0))
    print("Min BGR:", np.min(bgrs, axis=0))
    print("Max BGR:", np.max(bgrs, axis=0))
    # In HSV:
    hsvs = cv2.cvtColor(bgrs.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3)
    print("Mean HSV:", np.mean(hsvs, axis=0))
