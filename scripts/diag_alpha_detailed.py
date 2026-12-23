import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Let's inspect where alpha > 128 (classified as foreground)
ys, xs = np.where(alpha > 128)
print("Foreground Y range:", np.min(ys), "to", np.max(ys))
print("Foreground X range:", np.min(xs), "to", np.max(xs))

# Check table at bottom:
# Let's see vertical distribution of alpha: mean alpha per horizontal row
row_alpha = np.mean(alpha, axis=1)
print("\nRow alpha mean from y=1200 down to 1920 in steps of 100:")
for y in range(1200, 1920, 100):
    print(f"  y={y}: mean alpha = {row_alpha[y]:.1f}")

# Check columns: mean alpha per vertical column around shoulders (y: 600 to 1400)
col_alpha_mid = np.mean(alpha[600:1400, :], axis=0)
print("\nCol alpha mean (y: 600-1400) in steps of 50:")
for x in range(0, 1080, 100):
    print(f"  x={x}: mean alpha = {col_alpha_mid[x]:.1f}")

# Let's check the speaker's right shoulder / arm (which is viewer's right or viewer's left?)
# If speaker faces camera:
# Speaker's right arm is on the VIEWER's LEFT (x < 540)
# Speaker's left arm is on the VIEWER's RIGHT (x > 540)
# But let's check both sides!
# Let's save a visual representation showing where alpha is high superimposed on the original frame
# so we can see exactly what RVM captured as foreground!
vis = orig.copy()
# Tint alpha onto vis: Green where alpha > 128, Red where 20 < alpha <= 128
vis[alpha > 128, 1] = np.clip(vis[alpha > 128, 1].astype(int) + 80, 0, 255).astype(np.uint8)
vis[(alpha > 20) & (alpha <= 128), 2] = np.clip(vis[(alpha > 20) & (alpha <= 128), 2].astype(int) + 120, 0, 255).astype(np.uint8)
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_alpha_overlay_f75.jpg', vis)
print("Saved diag_alpha_overlay_f75.jpg")
