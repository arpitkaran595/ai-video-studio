import cv2
import numpy as np

rgba = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_4_subject_cutout.png', cv2.IMREAD_UNCHANGED)
b, g, r, a = cv2.split(rgba)

# Look at hair boundary (y: 320 to 450, x: 420 to 680)
hair_mask = (a > 10) & (a < 230) & (np.arange(1920)[:, None] >= 320) & (np.arange(1920)[:, None] <= 450)
hy, hx = np.where(hair_mask)

print("Hair edge pixel count:", len(hy))
hair_r = r[hy, hx]
hair_g = g[hy, hx]
hair_b = b[hy, hx]
hair_a = a[hy, hx]

print("Mean R:", np.mean(hair_r), "Mean G:", np.mean(hair_g), "Mean B:", np.mean(hair_b))
# Check how many pixels have R > B + 25 (warm reddish/yellowish tint)
fringe = (hair_r > hair_b + 25)
print(f"Pixels with warm fringe (R > B + 25): {np.count_nonzero(fringe)} / {len(hy)} ({np.count_nonzero(fringe)/len(hy)*100:.1f}%)")

# Sample a few fringe pixels:
for idx in range(min(5, len(hy))):
    if fringe[idx]:
        print(f"  Pixel at y={hy[idx]}, x={hx[idx]}: RGB=({hair_r[idx]}, {hair_g[idx]}, {hair_b[idx]}), Alpha={hair_a[idx]}")
