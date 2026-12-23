import cv2
import numpy as np

# Load video and check hands across frames 60 to 91
cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
cap.set(cv2.CAP_PROP_POS_FRAMES, 60)

hand_y_mins = []
hand_y_maxs = []

for f in range(32):
    ret, frame = cap.read()
    # Let's crop around the lower torso / hands: y: 1100 to 1600, x: 300 to 800
    # In this region, what is moving between frame f and frame f+1?
    pass

cap.release()
print("Done check.")
