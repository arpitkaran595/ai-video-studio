import cv2
import numpy as np

patch_gray = cv2.cvtColor(cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')[900:1250, 150:380], cv2.COLOR_BGR2GRAY)
ph, pw = patch_gray.shape

# Compute horizontal gradient Sobel X
gx = np.abs(cv2.Sobel(patch_gray, cv2.CV_64F, 1, 0, ksize=3))

# For each row, find the peak gradient:
seam_xs = []
for r in range(ph):
    row = gx[r, :]
    # Look between x_rel in [40, 160] (corresponding to absolute x in [190, 310])
    p_x = 40 + np.argmax(row[40:160])
    seam_xs.append(p_x)

seam_abs_xs = np.array(seam_xs) + 150
print(f"Detected seam between chair and arm:")
for y_rel in [0, 50, 100, 150, 200, 250, 300]:
    print(f"  y={900+y_rel}: Seam X={seam_abs_xs[y_rel]} (Gradient val={gx[y_rel, seam_xs[y_rel]]:.1f})")
