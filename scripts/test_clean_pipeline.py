import cv2
import numpy as np

# Load Frame 75
orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha_raw = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
H, S, V = cv2.split(hsv)
gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)

refined_alpha = alpha_raw.astype(np.float32)

# -------------------------------------------------------------
# 1. Table removal at bottom (y > 1400)
# -------------------------------------------------------------
# Detect hands and dark clothing in lower half
skin_mask = (H >= 4) & (H <= 18) & (S >= 40) & (S <= 160) & (V >= 90) & (np.arange(h)[:, None] >= 900)
# Dilate skin mask slightly to protect finger edges and jewelry
kernel_skin = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
skin_protected = cv2.dilate(skin_mask.astype(np.uint8), kernel_skin).astype(bool)

dark_clothing_mask = (V <= 60) & (np.arange(h)[:, None] >= 900)
kernel_body = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
body_protected = cv2.dilate(dark_clothing_mask.astype(np.uint8), kernel_body).astype(bool)

person_protected_lower = skin_protected | body_protected

# Below y = 1620: 100% table/floor, no person exists
refined_alpha[1620:, :] = 0.0

# Between y = 1400 and 1620: suppress table surface where NOT protected as person
table_candidates = (np.arange(h)[:, None] >= 1400) & (np.arange(h)[:, None] < 1620) & (~person_protected_lower)
# Check if pixel is table-like (V > 65 or grey/warm table surface)
refined_alpha[table_candidates & (V > 60)] = 0.0

# -------------------------------------------------------------
# 2. Chair removal behind shoulders and arms (y in [750, 1400])
# -------------------------------------------------------------
# Chair is grey mesh fabric: S < 45, V in [70, 155], neutral chroma
# Located outside the torso core (x < 360 on left, x > 720 on right)
chair_region_left = (np.arange(h)[:, None] >= 750) & (np.arange(h)[:, None] <= 1400) & (np.arange(w)[None, :] < 360)
chair_region_right = (np.arange(h)[:, None] >= 750) & (np.arange(h)[:, None] <= 1400) & (np.arange(w)[None, :] > 720)

is_grey_mesh = (S < 45) & (V >= 70) & (V <= 155) & (~skin_protected)

# Suppress chair mesh
refined_alpha[chair_region_left & is_grey_mesh] = 0.0
refined_alpha[chair_region_right & is_grey_mesh] = 0.0

# -------------------------------------------------------------
# 3. Smooth transitions with guided filter / bilateral
# -------------------------------------------------------------
refined_alpha_u8 = np.clip(refined_alpha, 0, 255).astype(np.uint8)
# Preserve hair soft edge from RVM (y < 750) by keeping original RVM alpha in the head/hair region!
refined_alpha_u8[:750, :] = alpha_raw[:750, :]

# Apply bilateral filter to smooth edges and remove isolated pixel noise
smooth_alpha = cv2.bilateralFilter(refined_alpha_u8, d=5, sigmaColor=25, sigmaSpace=25)

# Save refined alpha
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_refined_alpha_f75.png', smooth_alpha)

# Create cutout and composite on checkerboard and on slate-indigo background
bgr = orig.copy()
# Apply despill to bgr where alpha is semi-transparent and y < 650
b_chan, g_chan, r_chan = cv2.split(bgr)
hair_edge = (smooth_alpha > 10) & (smooth_alpha < 240) & (np.arange(h)[:, None] < 650)
spill = hair_edge & (r_chan > np.maximum(g_chan, b_chan))
r_chan[spill] = np.maximum(g_chan[spill], b_chan[spill])
bgr_clean = cv2.merge([b_chan, g_chan, r_chan])

# Cutout RGBA
rgba_clean = np.dstack([bgr_clean, smooth_alpha])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_cutout_clean_f75.png', rgba_clean)

# Checkerboard background (high contrast to reveal any remaining chair/table fragments)
chk = np.zeros((h, w, 3), dtype=np.uint8)
sq = 60
for r_i in range(0, h, sq):
    for c_i in range(0, w, sq):
        color = (220, 220, 220) if ((r_i//sq) + (c_i//sq)) % 2 == 0 else (140, 140, 140)
        chk[r_i:r_i+sq, c_i:c_i+sq] = color

a_norm = (smooth_alpha.astype(float) / 255.0)[:, :, None]
comp_chk = (bgr_clean.astype(float) * a_norm + chk.astype(float) * (1.0 - a_norm)).astype(np.uint8)
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_comp_checkerboard_f75.jpg', comp_chk)

# Three-layer composite with replacement background and Fire Opal
bg = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_000_f60_5_layer1_2_bg_gem.jpg')
comp_final = (bgr_clean.astype(float) * a_norm + bg.astype(float) * (1.0 - a_norm)).astype(np.uint8)
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_comp_three_layer_clean_f75.jpg', comp_final)

print("Refinement pipeline test complete for Frame 75.")
