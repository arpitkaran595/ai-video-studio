import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')

for y in [850, 950, 1050, 1150]:
    row = orig[y, 650:1050]
    # Blazer is mean BGR < 65
    blazer_xs = np.where(np.mean(row, axis=1) < 65)[0] + 650
    chair_xs = np.where((np.mean(row, axis=1) >= 75) & (np.mean(row, axis=1) <= 125))[0] + 650
    if len(blazer_xs) > 0:
        print(f"y={y}: Blazer X=[{np.min(blazer_xs)}, {np.max(blazer_xs)}], Chair X=[{np.min(chair_xs) if len(chair_xs)>0 else -1}, {np.max(chair_xs) if len(chair_xs)>0 else -1}]")
