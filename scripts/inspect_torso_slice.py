import cv2
import numpy as np

# Load Frame 75
orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Let's inspect the speaker's torso, arms, hands and the chair:
# Let's see: what makes the speaker distinct from the chair and table?
# 1. Torso: Dark jacket / blazer.
# What are the blazer's color boundaries?
# 2. Shirt: White collar / v-neck inner shirt.
# 3. Hands & Wrists: Skin and wristwatch.
# 4. Chair: What is the chair made of?
# The chair has a specific grey mesh/fabric color and texture.
# What is the table? The table is a flat horizontal surface.

# Let's inspect the color differences in Lab space:
lab = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB)
L, A, B = cv2.split(lab)

# Let's examine a horizontal slice through the torso and chair at y = 1000:
# From x = 0 to 1080:
# Where is the left chair?
# Where is the left arm?
# Where is the chest?
# Where is the right arm?
# Where is the right chair?
print("Profile across row y=1000 in steps of 20px:")
for x in range(150, 950, 40):
    bgr = orig[1000, x]
    print(f"x={x:3d}: BGR=[{bgr[0]:3d},{bgr[1]:3d},{bgr[2]:3d}], L={L[1000, x]:3d}, a={A[1000, x]:3d}, b={B[1000, x]:3d}")
