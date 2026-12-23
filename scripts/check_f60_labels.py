"""
scripts/check_f60_labels.py
"""
import cv2
import numpy as np

def check():
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)
    ret, f60 = cap.read()
    cap.release()

    # Slice at Y in [1500, 1550], X in [1010, 1075]
    slice_bgr = f60[1500:1550, 1010:1075]
    hsv = cv2.cvtColor(slice_bgr, cv2.COLOR_BGR2HSV)
    b_ch, g_ch, r_ch = cv2.split(slice_bgr)
    
    is_skin = (r_ch.astype(int) - b_ch.astype(int) >= 25)
    print("Number of skin pixels in [1500:1550, 1010:1075]:", np.sum(is_skin))
    print("Mean BGR:", np.mean(slice_bgr, axis=(0, 1)))
    print("Mean V:", np.mean(hsv[:, :, 2]), "Mean S:", np.mean(hsv[:, :, 1]))

if __name__ == "__main__":
    check()
