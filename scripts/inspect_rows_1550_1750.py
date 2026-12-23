import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
h, w = orig.shape[:2]

print("Profile across row y=1550 in steps of 40px:")
for x in range(0, 1080, 50):
    bgr = orig[1550, x]
    lum = int(0.114*bgr[0] + 0.587*bgr[1] + 0.299*bgr[2])
    print(f"x={x:4d}: BGR=[{bgr[0]:3d},{bgr[1]:3d},{bgr[2]:3d}] L={lum:3d}")

print("\nProfile across row y=1750 in steps of 40px:")
for x in range(0, 1080, 50):
    bgr = orig[1750, x]
    lum = int(0.114*bgr[0] + 0.587*bgr[1] + 0.299*bgr[2])
    print(f"x={x:4d}: BGR=[{bgr[0]:3d},{bgr[1]:3d},{bgr[2]:3d}] L={lum:3d}")
