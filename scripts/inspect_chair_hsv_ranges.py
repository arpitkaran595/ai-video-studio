import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
H, S, V = cv2.split(hsv)

# Left chair patch: x in [150, 270], y in [950, 1250]
chair_l = orig[950:1250, 150:270]
chair_l_hsv = hsv[950:1250, 150:270]
print("Left chair patch:")
print("  BGR Mean:", np.mean(chair_l, axis=(0,1)))
print("  HSV Mean (H, S, V):", np.mean(chair_l_hsv, axis=(0,1)))
print("  HSV Min:", np.min(chair_l_hsv[:, :, 0]), np.min(chair_l_hsv[:, :, 1]), np.min(chair_l_hsv[:, :, 2]))
print("  HSV Max:", np.max(chair_l_hsv[:, :, 0]), np.max(chair_l_hsv[:, :, 1]), np.max(chair_l_hsv[:, :, 2]))

# Right chair patch: x in [850, 1000], y in [950, 1250]
chair_r = orig[950:1250, 850:1000]
chair_r_hsv = hsv[950:1250, 850:1000]
print("\nRight chair patch:")
print("  BGR Mean:", np.mean(chair_r, axis=(0,1)))
print("  HSV Mean (H, S, V):", np.mean(chair_r_hsv, axis=(0,1)))
print("  HSV Min:", np.min(chair_r_hsv[:, :, 0]), np.min(chair_r_hsv[:, :, 1]), np.min(chair_r_hsv[:, :, 2]))
print("  HSV Max:", np.max(chair_r_hsv[:, :, 0]), np.max(chair_r_hsv[:, :, 1]), np.max(chair_r_hsv[:, :, 2]))
