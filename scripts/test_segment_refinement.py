import cv2
import numpy as np

# Load Frame 75
orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha_rvm = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Let's inspect the chair vs blazer on the left and right:
# In the original frame:
# Convert to Lab
lab = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB)
L = lab[:, :, 0]

# Let's visualize where the chair is:
# Chair characteristics:
# In regions y in [750, 1400], x < 350 (left of torso) or x > 750 (right of torso):
# Chair has L in [85, 145], and saturation is low (grey)
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
H, S, V = cv2.split(hsv)

is_grey_chair = (S < 45) & (V > 65) & (V < 160)
is_dark_blazer = (V <= 65)
is_skin = (H >= 4) & (H <= 20) & (S >= 40) & (V >= 90)
is_light_shirt = (S < 35) & (V >= 180)

print(f"Total grey chair pixels in frame: {np.count_nonzero(is_grey_chair)}")
print(f"Total dark blazer pixels in frame: {np.count_nonzero(is_dark_blazer)}")
print(f"Total skin pixels in frame: {np.count_nonzero(is_skin)}")

# Let's see: In RVM alpha where alpha > 128:
# What fraction of the foreground is chair?
fg_chair = (alpha_rvm > 128) & is_grey_chair
print(f"Foreground pixels classified as grey chair: {np.count_nonzero(fg_chair)}")

# Where are these fg_chair pixels located?
fcy, fcx = np.where(fg_chair)
print(f"Chair in foreground: X=[{np.min(fcx)}, {np.max(fcx)}], Y=[{np.min(fcy)}, {np.max(fcy)}]")

# Look at the table at the bottom (y > 1500):
# What are the table pixels?
# Table is flat surface below the hands
# Let's inspect table colors at y > 1650:
table_mask = (np.arange(h)[:, None] > 1650)
print(f"Foreground pixels in table region (y > 1650): {np.count_nonzero((alpha_rvm > 128) & table_mask)}")
