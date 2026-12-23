import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Let's inspect the original image visually by analyzing distinct regions
# 1. Left side (x: 100 to 450, y: 600 to 1200)
# What is in orig[600:1200, 100:450]?
# 2. Right side (x: 700 to 1050, y: 600 to 1200)
# 3. Bottom (y: 1300 to 1920)

# Let's inspect where the speaker's torso/arms actually are:
# Convert to HSV to separate skin, clothing, and background
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)

# Speaker clothing: dark navy/black jacket
jacket_mask = (orig[:, :, 0] < 80) & (orig[:, :, 1] < 80) & (orig[:, :, 2] < 90)
print("Jacket mask pixel count:", np.count_nonzero(jacket_mask))
jy, jx = np.where(jacket_mask)
print(f"Jacket bounding box: X=[{np.min(jx)}, {np.max(jx)}], Y=[{np.min(jy)}, {np.max(jy)}]")

# Speaker skin: face and hands
# HSV skin range roughly H: 0-25, S: 30-180, V: 70-255
skin_mask = (hsv[:, :, 0] >= 0) & (hsv[:, :, 0] <= 25) & (hsv[:, :, 1] >= 30) & (hsv[:, :, 1] <= 200) & (hsv[:, :, 2] >= 70)
print("Skin mask pixel count:", np.count_nonzero(skin_mask))
sy, sx = np.where(skin_mask)
print(f"Skin bounding box: X=[{np.min(sx)}, {np.max(sx)}], Y=[{np.min(sy)}, {np.max(sy)}]")

# Where are the hands?
# Hands are below y > 900
hands_mask = skin_mask & (np.arange(h)[:, None] > 900)
hy, hx = np.where(hands_mask)
if len(hx) > 0:
    print(f"Hands bounding box: X=[{np.min(hx)}, {np.max(hx)}], Y=[{np.min(hy)}, {np.max(hy)}]")

# Now look at alpha where it is NOT jacket and NOT skin:
non_person = (alpha > 50) & (~jacket_mask) & (~skin_mask)
npy, npx = np.where(non_person)
print(f"Non-person alpha > 50 count: {len(npy)}")
print(f"Non-person alpha bounds: X=[{np.min(npx)}, {np.max(npx)}], Y=[{np.min(npy)}, {np.max(npy)}]")

# Let's see what colors are in the non-person regions that RVM marked as foreground!
print("Mean BGR of non-person marked as foreground:", np.mean(orig[non_person], axis=0))
