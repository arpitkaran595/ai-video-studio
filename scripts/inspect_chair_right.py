import cv2
import numpy as np

right = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_chair_right_f75.jpg')
alpha_f75 = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
alpha_right = alpha_f75[700:1400, 650:1080]

for y_rel in [100, 250, 400, 550]: # y = 800, 950, 1100, 1250
    print(f"\nViewer Right Row y={700+y_rel}:")
    row = right[y_rel, :]
    row_a = alpha_right[y_rel, :]
    for x_rel in range(0, 430, 30):
        x = 650 + x_rel
        b, g, r = row[x_rel]
        print(f"  x={x:4d}: BGR=[{b:3d},{g:3d},{r:3d}] (L={0.114*b+0.587*g+0.299*r:.0f}), alpha={row_a[x_rel]:3d}")
