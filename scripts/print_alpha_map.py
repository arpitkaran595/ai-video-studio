import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
h, w = orig.shape[:2]

# Let's inspect downsampled 36x20 version of orig and alpha
small_orig = cv2.resize(orig, (20, 36))
small_alpha = cv2.resize(alpha, (20, 36))

print("Scene layout (Alpha map):")
for r in range(36):
    y_coord = int(r * (h / 36))
    row_str = f"y={y_coord:4d}: "
    for c in range(20):
        val = small_alpha[r, c]
        if val > 200:
            char = "#"  # solid foreground
        elif val > 50:
            char = "+"  # semi-transparent
        elif val > 10:
            char = "."  # faint
        else:
            char = " "  # background
    row_str += "".join(char for char in [
        "#" if small_alpha[r, c] > 200 else ("+" if small_alpha[r, c] > 50 else ("." if small_alpha[r, c] > 10 else " "))
        for c in range(20)
    ])
    print(row_str)
