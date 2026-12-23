import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha_rvm = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Initialize GrabCut mask
gc_mask = np.full((h, w), cv2.GC_PR_BGD, dtype=np.uint8)

# 1. Definite Background:
# - Where RVM alpha is near zero
gc_mask[alpha_rvm < 15] = cv2.GC_BGD
# - Bottom table (y > 1620)
gc_mask[1620:, :] = cv2.GC_BGD
# - Extreme left chair (x < 160, y in [700, 1400])
gc_mask[700:1400, :160] = cv2.GC_BGD
# - Extreme right chair (x > 900, y in [700, 1400])
gc_mask[700:1400, 900:] = cv2.GC_BGD

# 2. Probable Foreground:
# Anywhere RVM alpha is high
gc_mask[alpha_rvm > 120] = cv2.GC_PR_FGD

# 3. Definite Foreground (Anchor seeds for the person):
# - Head & Face core: y in [350, 700], x in [420, 660]
gc_mask[350:700, 420:660] = cv2.GC_FGD
# - Chest / Torso core: y in [750, 1250], x in [450, 630]
gc_mask[750:1250, 450:630] = cv2.GC_FGD

# Run GrabCut with 3 iterations
bgd_model = np.zeros((1, 65), np.float64)
fgd_model = np.zeros((1, 65), np.float64)

print("Running seeded GrabCut...")
cv2.grabCut(orig, gc_mask, None, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_MASK)

# Resulting binary mask
result_fg = np.where((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

# Check what happened to chair and table:
chair_l = result_fg[950, 250]
chair_r = result_fg[1000, 950]
table_b = result_fg[1800, 540]
chest_p = result_fg[1000, 540]
print(f"Results: Chair_L={chair_l}, Chair_R={chair_r}, Table={table_b}, Chest={chest_p}")

# Save the resulting refined mask
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_seeded_grabcut_f75.png', result_fg)
print("Saved diag_seeded_grabcut_f75.png")
