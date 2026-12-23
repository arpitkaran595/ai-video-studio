import cv2
import numpy as np

f75 = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
edges = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/diag_canny_edges_f75.jpg')
gray = cv2.cvtColor(f75, cv2.COLOR_BGR2GRAY)

# Let's inspect the shoulder silhouette on viewer's left:
# Between y=800 and y=1100:
# Where is the outer edge of the blazer?
# Let's search each row from x=150 to 400 for the edge and color transition:
print("Viewer Left: Shoulder boundary search (y=800 to 1100 in steps of 50):")
for y in range(800, 1150, 50):
    row_g = gray[y, 150:420]
    # Edge gradient
    grad = np.abs(np.diff(row_g.astype(float)))
    peak_x = 150 + np.argmax(grad)
    print(f"  y={y}: Max gradient at x={peak_x} (val={np.max(grad):.1f}), gray before={gray[y, peak_x-10]}, gray after={gray[y, peak_x+10]}")

print("\nViewer Right: Shoulder boundary search (y=800 to 1100 in steps of 50):")
for y in range(800, 1150, 50):
    row_g = gray[y, 750:1000]
    grad = np.abs(np.diff(row_g.astype(float)))
    peak_x = 750 + np.argmax(grad)
    print(f"  y={y}: Max gradient at x={peak_x} (val={np.max(grad):.1f}), gray before={gray[y, peak_x-10]}, gray after={gray[y, peak_x+10]}")
