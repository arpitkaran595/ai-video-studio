import cv2
import numpy as np

# Load frames 60, 75, 91
cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
for f_idx in [60, 75, 91]:
    cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
    ret, frame = cap.read()
    # Save a clean crop of the torso/chair area (x: 0 to 450, y: 700 to 1400) - viewer's left
    cv2.imwrite(f'jobs/rough-cut-test-02/checkpoint2_32frames/diag_chair_left_f{f_idx}.jpg', frame[700:1400, 0:450])
    # And viewer's right (x: 650 to 1080, y: 700 to 1400)
    cv2.imwrite(f'jobs/rough-cut-test-02/checkpoint2_32frames/diag_chair_right_f{f_idx}.jpg', frame[700:1400, 650:1080])
    # And bottom table (y: 1300 to 1920, x: 0 to 1080)
    cv2.imwrite(f'jobs/rough-cut-test-02/checkpoint2_32frames/diag_table_f{f_idx}.jpg', frame[1300:1920, :])
cap.release()
print("Saved chair and table crops for frames 60, 75, 91.")
