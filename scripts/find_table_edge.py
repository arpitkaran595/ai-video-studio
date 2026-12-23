import cv2
import numpy as np

# Load Frame 75 original
orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
h, w = orig.shape[:2]

# Let's inspect:
# 1. Table boundary:
# Where is the edge of the table?
# In vertical video, where does the table start?
# Let's compute vertical gradient / horizontal edges: Sobel Y
gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
sobel_y_abs = np.abs(sobel_y)

# Let's see where the strong horizontal edges are between y=1200 and y=1800:
mean_edge_per_row = np.mean(sobel_y_abs, axis=1)
for y in range(1200, 1920, 50):
    print(f"Row {y:4d}: mean Sobel Y = {mean_edge_per_row[y]:.1f}")

# Look at top peak edge between 1300 and 1700:
table_edge_y = 1200 + np.argmax(mean_edge_per_row[1200:1800])
print(f"Strongest horizontal edge in lower half is at y = {table_edge_y} (val={mean_edge_per_row[table_edge_y]:.1f})")

# Let's inspect what is at y=table_edge_y:
print(f"Values at y={table_edge_y} across x=[200, 400, 600, 800]:")
for x in [200, 400, 600, 800]:
    print(f"  x={x}: BGR={orig[table_edge_y, x]}")
