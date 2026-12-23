import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
fgr = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_4_subject_cutout.png', cv2.IMREAD_UNCHANGED)

# Let's inspect hair boundary for red/yellow fringe:
# Hair top is around y: 320 to 450, x: 450 to 650
# Let's inspect pixels where alpha is between 20 and 240 (semi-transparent hair boundary)
hair_y, hair_x = np.where((alpha > 20) & (alpha < 240) & (np.arange(1920)[:, None] < 500))
print(f"Hair semi-transparent pixels count: {len(hair_y)}")
if len(hair_y) > 0:
    # Check RGB colors in fgr vs orig
    fgr_bgr = fgr[hair_y, hair_x, :3]
    orig_bgr = orig[hair_y, hair_x]
    print("Mean orig BGR in hair edge:", np.mean(orig_bgr, axis=0))
    print("Mean fgr BGR in hair edge:", np.mean(fgr_bgr, axis=0))
    # In BGR: Red/Yellow fringe means high R and G, low B (in RGB: R is high, G is high, B is low)
    # Check if R > B + 30
    red_fringe_count = np.count_nonzero(fgr_bgr[:, 2] > fgr_bgr[:, 0] + 30)
    print(f"Red/yellow fringe pixels in hair (R > B + 30): {red_fringe_count} / {len(hair_y)} ({red_fringe_count/len(hair_y)*100:.1f}%)")

# Let's inspect what is on the chair:
# Look at x: 750-1050, y: 700-1100 (viewer's right, behind speaker's left shoulder)
# and x: 150-350, y: 700-1100 (viewer's left, behind speaker's right shoulder)
patch_left = orig[700:1100, 150:350]
patch_right = orig[700:1100, 750:1050]
print("Mean BGR in left shoulder region (150-350, 700-1100):", np.mean(patch_left, axis=(0,1)))
print("Mean BGR in right shoulder region (750-1050, 700-1100):", np.mean(patch_right, axis=(0,1)))

# Let's save crops to disk so we can examine them!
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_hair_f75.jpg', orig[300:550, 400:700])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_hair_alpha_f75.png', alpha[300:550, 400:700])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_left_shoulder_f75.jpg', orig[600:1100, 100:450])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_left_alpha_f75.png', alpha[600:1100, 100:450])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_right_shoulder_f75.jpg', orig[600:1100, 700:1050])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_right_alpha_f75.png', alpha[600:1100, 700:1050])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_table_bottom_f75.jpg', orig[1400:1920, 200:880])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_crop_table_alpha_f75.png', alpha[1400:1920, 200:880])
print("Saved diagnostic crops to disk.")
