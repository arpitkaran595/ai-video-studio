import cv2
import numpy as np

alpha_raw = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
alpha_clean = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/test_cutout_f75.png', cv2.IMREAD_UNCHANGED)[:, :, 3]

# 1. Left chair region (behind speaker's right shoulder/arm: x in [100, 270], y in [850, 1300])
print("Speaker's right shoulder/arm (Viewer-Left) chair region:")
print("  Raw RVM alpha mean:", np.mean(alpha_raw[850:1300, 100:270]), "pixels > 50:", np.count_nonzero(alpha_raw[850:1300, 100:270] > 50))
print("  Clean alpha mean:", np.mean(alpha_clean[850:1300, 100:270]), "pixels > 50:", np.count_nonzero(alpha_clean[850:1300, 100:270] > 50))

# 2. Table region (y > 1620)
print("\nBottom table region (y > 1620):")
print("  Raw RVM alpha mean:", np.mean(alpha_raw[1620:, :]), "pixels > 50:", np.count_nonzero(alpha_raw[1620:, :]))
print("  Clean alpha mean:", np.mean(alpha_clean[1620:, :]), "pixels > 50:", np.count_nonzero(alpha_clean[1620:, :]))

# 3. Speaker's right arm (blazer sleeve: x in [250, 360], y in [950, 1250])
print("\nSpeaker's right blazer arm:")
print("  Raw RVM alpha mean:", np.mean(alpha_raw[950:1250, 250:360]))
print("  Clean alpha mean:", np.mean(alpha_clean[950:1250, 250:360]))

# 4. Speaker's hands (x in [450, 680], y in [1100, 1450])
print("\nSpeaker's hands:")
print("  Raw RVM alpha mean:", np.mean(alpha_raw[1100:1450, 450:680]))
print("  Clean alpha mean:", np.mean(alpha_clean[1100:1450, 450:680]))

# 5. Hair boundary (x in [420, 660], y in [320, 480])
print("\nHair boundary:")
print("  Raw RVM alpha mean:", np.mean(alpha_raw[320:480, 420:660]))
print("  Clean alpha mean:", np.mean(alpha_clean[320:480, 420:660]))
