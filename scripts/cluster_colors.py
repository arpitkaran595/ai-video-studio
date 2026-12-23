import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
h, w = orig.shape[:2]

# Let's inspect different vertical sections:
# Head: y: 300 to 700
# Neck / Chest: y: 700 to 950
# Torso & Arms: y: 950 to 1400
# Table & Hands: y: 1400 to 1920

# Let's print out the major color clusters in each section
for name, y1, y2 in [("Head", 300, 700), ("Chest", 700, 950), ("Torso", 950, 1400), ("Lower/Table", 1400, 1920)]:
    sec = orig[y1:y2, :]
    # Reshape and find top colors via k-means
    pixels = sec.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    flags = cv2.KMEANS_RANDOM_CENTERS
    _, labels, centers = cv2.kmeans(pixels, 4, None, criteria, 10, flags)
    centers_bgr = np.uint8(centers)
    counts = np.bincount(labels.flatten())
    print(f"\n--- Section: {name} (y: {y1}-{y2}) ---")
    for i in range(4):
        pct = (counts[i] / len(labels)) * 100
        b, g, r = centers_bgr[i]
        print(f"  Cluster {i}: BGR=[{b:3d}, {g:3d}, {r:3d}] (RGB=[{r:3d}, {g:3d}, {b:3d}]) -> {pct:4.1f}%")
