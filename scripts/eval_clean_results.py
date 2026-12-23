import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
ref_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_refined_alpha_f75.png', cv2.IMREAD_GRAYSCALE)
comp_chk = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_comp_checkerboard_f75.jpg')

# 1. Table region (y: 1650 to 1920)
print("Table region (y > 1650):")
print("  Raw alpha mean:", np.mean(raw_a[1650:, :]), "max:", np.max(raw_a[1650:, :]))
print("  Refined alpha mean:", np.mean(ref_a[1650:, :]), "max:", np.max(ref_a[1650:, :]))

# 2. Left chair (x: 100 to 300, y: 850 to 1300)
print("\nLeft chair (x: 100-300, y: 850-1300):")
print("  Raw alpha mean:", np.mean(raw_a[850:1300, 100:300]), "max:", np.max(raw_a[850:1300, 100:300]))
print("  Refined alpha mean:", np.mean(ref_a[850:1300, 100:300]), "max:", np.max(ref_a[850:1300, 100:300]))

# 3. Right chair (x: 800 to 1050, y: 850 to 1300)
print("\nRight chair (x: 800-1050, y: 850-1300):")
print("  Raw alpha mean:", np.mean(raw_a[850:1300, 800:1050]), "max:", np.max(raw_a[850:1300, 800:1050]))
print("  Refined alpha mean:", np.mean(ref_a[850:1300, 800:1050]), "max:", np.max(ref_a[850:1300, 800:1050]))

# 4. Hands (y in [1100, 1500], x in [450, 680])
print("\nHands region (x: 450-680, y: 1100-1500):")
print("  Raw alpha mean:", np.mean(raw_a[1100:1500, 450:680]), "min:", np.min(raw_a[1100:1500, 450:680]))
print("  Refined alpha mean:", np.mean(ref_a[1100:1500, 450:680]), "min:", np.min(ref_a[1100:1500, 450:680]))

# 5. Hair (y in [320, 500], x in [420, 660])
print("\nHair region (x: 420-660, y: 320-500):")
print("  Raw alpha mean:", np.mean(raw_a[320:500, 420:660]))
print("  Refined alpha mean:", np.mean(ref_a[320:500, 420:660]))
