import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)

# Crop hands region: y in [1100, 1600], x in [400, 800]
hands_orig = orig[1100:1600, 400:800]
hands_alpha = raw_a[1100:1600, 400:800]

# Save side by side
hands_side = np.hstack([hands_orig, cv2.cvtColor(hands_alpha, cv2.COLOR_GRAY2BGR)])
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_hands_f75.jpg', hands_side)
print("Saved diag_hands_f75.jpg")
