import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Let's inspect the color differences:
# Let's convert to Lab color space (L: lightness, a: green-red, b: blue-yellow)
lab = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB)
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)

# Sample speaker jacket (dark):
# Sample around y=900 to 1200, x=450 to 650 (center of chest)
chest = orig[900:1200, 450:650]
chest_lab = lab[900:1200, 450:650]
print("Chest/Blazer Mean BGR:", np.mean(chest, axis=(0,1)))
print("Chest/Blazer Mean LAB (L, a, b):", np.mean(chest_lab, axis=(0,1)))

# Sample chair behind right shoulder (viewer's left: x=200-300, y=900-1100):
chair_l = orig[900:1100, 200:300]
chair_l_lab = lab[900:1100, 200:300]
print("Chair Viewer-Left Mean BGR:", np.mean(chair_l, axis=(0,1)))
print("Chair Viewer-Left Mean LAB (L, a, b):", np.mean(chair_l_lab, axis=(0,1)))

# Sample chair behind left shoulder (viewer's right: x=850-1000, y=850-1100):
chair_r = orig[850:1100, 850:1000]
chair_r_lab = lab[850:1100, 850:1000]
print("Chair Viewer-Right Mean BGR:", np.mean(chair_r, axis=(0,1)))
print("Chair Viewer-Right Mean LAB (L, a, b):", np.mean(chair_r_lab, axis=(0,1)))

# Notice Lightness (L):
# Blazer L is ~40-60!
# Chair L is ~110-150!
# That is a massive difference in lightness: L_chair > 100, L_blazer < 70!

# Now let's sample the hands and fingers:
# Where are the hands in frame 75?
# Let's find skin-like pixels in y: 1100 to 1600
lower_half = orig[1100:1600, :]
lower_hsv = hsv[1100:1600, :]
# Skin in HSV: H in [0, 25], S in [40, 200], V in [80, 255]
hand_mask = (lower_hsv[:, :, 0] <= 25) & (lower_hsv[:, :, 1] >= 40) & (lower_hsv[:, :, 2] >= 80)
hy, hx = np.where(hand_mask)
if len(hy) > 0:
    print(f"Hands found in lower half: {len(hy)} pixels. X range: [{np.min(hx)}, {np.max(hx)}], Y range: [{np.min(hy)+1100}, {np.max(hy)+1100}]")
    print("Hands Mean BGR:", np.mean(lower_half[hand_mask], axis=0))
    print("Hands Mean LAB:", np.mean(lab[1100:1600, :][hand_mask], axis=0))

# Now let's sample the table at y > 1650:
table = orig[1700:1920, 200:900]
table_lab = lab[1700:1920, 200:900]
print("Table Mean BGR:", np.mean(table, axis=(0,1)))
print("Table Mean LAB (L, a, b):", np.mean(table_lab, axis=(0,1)))
