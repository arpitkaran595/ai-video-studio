import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
lab = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB)
L, A, B = cv2.split(lab)
h, w = orig.shape[:2]

# Let's inspect where the speaker is in the lower region:
# Where are the speaker's hands, sleeves, and jacket at y > 1300?
print("Profile of lower half (y=1300 to 1800, x=540):")
for y in range(1300, 1900, 50):
    bgr = orig[y, 540]
    print(f"y={y:4d}, x=540: BGR=[{bgr[0]:3d},{bgr[1]:3d},{bgr[2]:3d}], L={L[y, 540]:3d}, a={A[y, 540]:3d}, b={B[y, 540]:3d}")

# Let's check where the hands/arms actually exist:
# In the video, the speaker is talking. Are the hands resting on the desk or gesturing above it?
# Let's find all pixels in y > 1200 that are part of the hands or dark sleeves:
# Sleeves: L < 75
# Hands: Skin color (a > 136 and b > 140, L > 120)
# Table: Flat light surface
