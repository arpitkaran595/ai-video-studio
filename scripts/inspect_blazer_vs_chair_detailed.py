import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')

# Blazer center: x in [420, 660], y in [850, 1250]
# Exclude white shirt: white shirt has V > 180 or L > 180
blazer = orig[850:1250, 420:660]
dark_blazer = blazer[np.mean(blazer, axis=2) < 70]
print("Dark blazer pixels count:", len(dark_blazer))
print("Dark blazer Mean BGR:", np.mean(dark_blazer, axis=0))
print("Dark blazer Max BGR:", np.max(dark_blazer, axis=0))

# Now look at the boundary:
# Where does the shoulder end and the chair begin?
# In frame 75:
# At y = 850: Where is the shoulder?
# At y = 950: Where is the shoulder?
# At y = 1050: Where is the arm?
# Let's inspect the exact profile at y = 850, 950, 1050, 1150:
for y in [850, 950, 1050, 1150]:
    row = orig[y, 100:450]
    # Print where BGR is < 60 (blazer) vs >= 75 (chair or wall)
    blazer_xs = np.where(np.mean(row, axis=1) < 65)[0] + 100
    chair_xs = np.where((np.mean(row, axis=1) >= 75) & (np.mean(row, axis=1) <= 125))[0] + 100
    if len(blazer_xs) > 0:
        print(f"y={y}: Blazer X=[{np.min(blazer_xs)}, {np.max(blazer_xs)}], Chair X=[{np.min(chair_xs) if len(chair_xs)>0 else -1}, {np.max(chair_xs) if len(chair_xs)>0 else -1}]")
