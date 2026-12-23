import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha_raw = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
H, S, V = cv2.split(hsv)
gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)

refined = alpha_raw.astype(float).copy()

# 1. Hair Despill:
b, g, r = cv2.split(orig)
hair_edge = (refined > 10) & (refined < 240) & (np.arange(h)[:, None] < 650)
spill = hair_edge & (r > np.maximum(g, b))
r_clean = r.copy()
r_clean[spill] = np.maximum(g[spill], b[spill])
clean_orig = cv2.merge([b, g, r_clean])

# 2. Table suppression at bottom:
# Skin in lower body
skin_lower = (H >= 4) & (H <= 18) & (S >= 40) & (S <= 160) & (V >= 90) & (np.arange(h)[:, None] >= 900)
# Dark clothing / pants
dark_clothing = (V <= 55) & (np.arange(h)[:, None] >= 900)

# Dilate to protect edges
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
protected_lower = cv2.dilate((skin_lower | dark_clothing).astype(np.uint8), kernel).astype(bool)

# Below y=1600: eliminate table
refined[1600:, :] = 0.0

# Between y=1380 and 1600: suppress table where not protected
table_mask = (np.arange(h)[:, None] >= 1380) & (np.arange(h)[:, None] < 1600) & (~protected_lower) & (V > 55)
refined[table_mask] = 0.0

# 3. Chair removal on viewer's left (behind speaker's right shoulder and arm):
# Y in [750, 1350], X in [80, 340]
# In this zone, the blazer arm is dark (V <= 65).
# The grey chair and background wall have V > 65.
chair_zone_l = (np.arange(h)[:, None] >= 750) & (np.arange(h)[:, None] <= 1350) & (np.arange(w)[None, :] <= 340)
# Suppress anything in this zone that is NOT dark blazer and NOT skin
chair_l_pixels = chair_zone_l & (V > 65) & (~skin_lower)
refined[chair_l_pixels] = 0.0

# 4. Chair removal on viewer's right (behind speaker's left shoulder and arm):
# Y in [850, 1350], X in [780, 1080]
# Chair mesh is outside the blazer arm
chair_zone_r = (np.arange(h)[:, None] >= 850) & (np.arange(h)[:, None] <= 1350) & (np.arange(w)[None, :] >= 780)
# Suppress grey chair mesh (S < 45, V > 70)
chair_r_pixels = chair_zone_r & (S < 45) & (V > 70) & (~skin_lower)
refined[chair_r_pixels] = 0.0

# 5. Edge smoothing on the alpha matte
refined_u8 = np.clip(refined, 0, 255).astype(np.uint8)
# Keep exact hair soft edge from RVM for head
refined_u8[:750, :] = alpha_raw[:750, :]

# Bilateral smoothing along the modified lower boundaries
smoothed_alpha = cv2.bilateralFilter(refined_u8, d=5, sigmaColor=25, sigmaSpace=25)

# Render on checkerboard background
chk = np.zeros((h, w, 3), dtype=np.uint8)
sq = 60
for r_i in range(0, h, sq):
    for c_i in range(0, w, sq):
        chk[r_i:r_i+sq, c_i:c_i+sq] = (220, 220, 220) if ((r_i//sq) + (c_i//sq)) % 2 == 0 else (140, 140, 140)

a_norm = (smoothed_alpha.astype(float) / 255.0)[:, :, None]
comp_chk = (clean_orig.astype(float) * a_norm + chk.astype(float) * (1.0 - a_norm)).astype(np.uint8)
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/test_comp_chk_f75.jpg', comp_chk)

# Three-layer composite
bg = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_000_f60_5_layer1_2_bg_gem.jpg')
comp_final = (clean_orig.astype(float) * a_norm + bg.astype(float) * (1.0 - a_norm)).astype(np.uint8)
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/test_comp_final_f75.jpg', comp_final)

# Also save transparent cutout
rgba = np.dstack([clean_orig, smoothed_alpha])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/test_cutout_f75.png', rgba)

print("Test complete. Saved test_comp_chk_f75.jpg, test_comp_final_f75.jpg, test_cutout_f75.png.")
