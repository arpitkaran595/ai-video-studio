import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)

# Let's crop the patch containing chair and arm (y: 900 to 1250, x: 150 to 380)
patch = orig[900:1250, 150:380]
patch_gray = gray[900:1250, 150:380]

# Compute gradient magnitude
gx = cv2.Sobel(patch_gray, cv2.CV_64F, 1, 0, ksize=3)
gy = cv2.Sobel(patch_gray, cv2.CV_64F, 0, 1, ksize=3)
mag = np.sqrt(gx**2 + gy**2)

# Save gradient map
mag_norm = np.clip(mag * 2, 0, 255).astype(np.uint8)
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_chair_arm_gradient.jpg', mag_norm)
print("Saved diag_chair_arm_gradient.jpg")
