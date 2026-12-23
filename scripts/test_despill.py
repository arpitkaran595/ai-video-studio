import cv2
import numpy as np

rgba = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_4_subject_cutout.png', cv2.IMREAD_UNCHANGED)
orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
b, g, r, a = cv2.split(rgba)

# Hair crop around y: 300 to 500, x: 420 to 680
crop_r = r[300:500, 420:680].copy()
crop_g = g[300:500, 420:680].copy()
crop_b = b[300:500, 420:680].copy()
crop_a = a[300:500, 420:680].copy()

# Semi-transparent hair mask
hair_edge = (crop_a > 15) & (crop_a < 235)

# Standard VFX Red/Yellow Despill:
# If R > max(G, B), clamp R to max(G, B)
excess_red = crop_r > np.maximum(crop_g, crop_b)
spill_mask = hair_edge & excess_red

print(f"Hair edge pixels: {np.count_nonzero(hair_edge)}")
print(f"Hair spill pixels before despill: {np.count_nonzero(spill_mask)}")

# Apply despill
despilled_r = crop_r.copy()
despilled_r[spill_mask] = np.maximum(crop_g[spill_mask], crop_b[spill_mask])

# Composite original vs despilled over slate-indigo background
bg_b, bg_g, bg_r = 38, 28, 24
a_norm = crop_a.astype(float) / 255.0

# Without despill
comp_before_b = crop_b.astype(float) * a_norm + bg_b * (1.0 - a_norm)
comp_before_g = crop_g.astype(float) * a_norm + bg_g * (1.0 - a_norm)
comp_before_r = crop_r.astype(float) * a_norm + bg_r * (1.0 - a_norm)
comp_before = cv2.merge([comp_before_b.astype(np.uint8), comp_before_g.astype(np.uint8), comp_before_r.astype(np.uint8)])

# With despill
comp_after_b = crop_b.astype(float) * a_norm + bg_b * (1.0 - a_norm)
comp_after_g = crop_g.astype(float) * a_norm + bg_g * (1.0 - a_norm)
comp_after_r = despilled_r.astype(float) * a_norm + bg_r * (1.0 - a_norm)
comp_after = cv2.merge([comp_after_b.astype(np.uint8), comp_after_g.astype(np.uint8), comp_after_r.astype(np.uint8)])

# Save side-by-side comparison
comparison = np.hstack([comp_before, comp_after])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_hair_despill_comparison.jpg', comparison)
print("Saved diag_hair_despill_comparison.jpg")
