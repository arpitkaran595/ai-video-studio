import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)

# Hands patch (y: 1100-1600, x: 400-800)
patch_orig = orig[1100:1600, 400:800]
patch_a = raw_a[1100:1600, 400:800]

# Where is alpha > 0 in this patch?
# And what are the colors in this patch?
hsv = cv2.cvtColor(patch_orig, cv2.COLOR_BGR2HSV)
# Hands are skin: H in [4, 18], S in [40, 160], V in [90, 240]
# Sleeves are dark: V < 60
# What is background fragment around the hand?
# The background is table/wall: L > 140, S < 30
bg_frag = (patch_a > 50) & (hsv[:, :, 1] < 30) & (hsv[:, :, 2] > 120)
print(f"Background fragments in hands patch where alpha > 50: {np.count_nonzero(bg_frag)} pixels")
