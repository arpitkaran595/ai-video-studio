import cv2
import numpy as np

patch_r_gray = cv2.cvtColor(cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')[900:1250, 750:1000], cv2.COLOR_BGR2GRAY)
ph, pw = patch_r_gray.shape

gx = np.abs(cv2.Sobel(patch_r_gray, cv2.CV_64F, 1, 0, ksize=3))

seam_xs_r = []
for r in range(ph):
    row = gx[r, :]
    # Look between x_rel in [40, 180] (corresponding to absolute x in [790, 930])
    p_x = 40 + np.argmax(row[40:180])
    seam_xs_r.append(p_x)

seam_abs_xs_r = np.array(seam_xs_r) + 750
print(f"Detected seam on viewer right:")
for y_rel in [0, 50, 100, 150, 200, 250, 300]:
    print(f"  y={900+y_rel}: Seam X={seam_abs_xs_r[y_rel]} (Gradient val={gx[y_rel, seam_xs_r[y_rel]]:.1f})")
