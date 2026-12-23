import cv2
import numpy as np

left = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_chair_left_f75.jpg')
right = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_chair_right_f75.jpg')
table = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_table_f75.jpg')

alpha_f75 = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)
alpha_left = alpha_f75[700:1400, 0:450]
alpha_right = alpha_f75[700:1400, 650:1080]
alpha_table = alpha_f75[1300:1920, :]

# Let's see: on viewer's left (0 to 450, 700 to 1400):
# Where is the chair vs where is the dark blazer arm?
# Let's print out the blazer vs chair colors on viewer's left:
# Blazer is dark (e.g. BGR < 60)
# Chair is grey (e.g. BGR 75-120)
# Background wall is light (e.g. BGR > 160)

for y_rel in [100, 250, 400, 550]: # y = 800, 950, 1100, 1250
    print(f"\nRow y={700+y_rel}:")
    row = left[y_rel, :]
    row_a = alpha_left[y_rel, :]
    # Let's find where wall ends, chair begins, and blazer begins:
    for x in range(0, 450, 30):
        b, g, r = row[x]
        print(f"  x={x:3d}: BGR=[{b:3d},{g:3d},{r:3d}] (L={0.114*b+0.587*g+0.299*r:.0f}), alpha={row_a[x]:3d}")
