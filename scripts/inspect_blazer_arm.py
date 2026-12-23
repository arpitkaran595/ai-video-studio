import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)

# Blazer arm: x in [280, 420], y in [950, 1250]
blazer_arm = orig[950:1250, 280:420]
blazer_hsv = hsv[950:1250, 280:420]

print("Blazer arm:")
print("  BGR Mean:", np.mean(blazer_arm, axis=(0,1)))
print("  HSV Mean:", np.mean(blazer_hsv, axis=(0,1)))
print("  HSV Min:", np.min(blazer_hsv[:, :, 0]), np.min(blazer_hsv[:, :, 1]), np.min(blazer_hsv[:, :, 2]))
print("  HSV Max:", np.max(blazer_hsv[:, :, 0]), np.max(blazer_hsv[:, :, 1]), np.max(blazer_hsv[:, :, 2]))
