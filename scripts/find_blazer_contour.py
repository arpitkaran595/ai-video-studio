import cv2
import numpy as np

# Load Frame 60, 75, 91
cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
frames = {}
for f in [60, 75, 91]:
    cap.set(cv2.CAP_PROP_POS_FRAMES, f)
    ret, frame = cap.read()
    frames[f] = frame
cap.release()

# Let's inspect Frame 75 in detail
f75 = frames[75]
gray = cv2.cvtColor(f75, cv2.COLOR_BGR2GRAY)

# Look at the speaker's shoulders:
# Head is at x in [380, 700], y in [300, 700]
# Shoulders:
# Where does the shoulder slope down from the neck?
# Left shoulder (viewer left): starts at x=400, y=750, slopes down to x=280, y=900, then arm goes down
# Right shoulder (viewer right): starts at x=680, y=750, slopes down to x=800, y=900, then arm goes down
# Where is the chair relative to these shoulder lines?
# On viewer left: The chair is outside the shoulder (x < 280 at y=900, x < 320 at y=1050)
# On viewer right: The chair is outside the shoulder (x > 800 at y=900, x > 780 at y=1050)

# Let's verify where the blazer contour is!
# Let's find edges using Canny on the smoothed gray image
blurred = cv2.GaussianBlur(gray, (5, 5), 0)
edges = cv2.Canny(blurred, 30, 80)

# Save edges overlay
edge_vis = f75.copy()
edge_vis[edges > 0] = [0, 0, 255] # Red edges
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_canny_edges_f75.jpg', edge_vis)
print("Saved diag_canny_edges_f75.jpg")
