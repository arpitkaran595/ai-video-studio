"""
scripts/check_subject_at_extreme_right.py — Check if subject ever exists at X > 975.
"""
import cv2
import numpy as np

def check():
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)

    max_skin_x_by_y = {}
    max_arm_x_by_y = {}

    for i in range(32):
        ret, frame = cap.read()
        if not ret:
            break
        b_ch, g_ch, r_ch = cv2.split(frame)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        H, S, V = cv2.split(hsv)

        # Skin condition: R - B >= 25, V >= 85, S >= 30
        is_skin = (r_ch.astype(int) - b_ch.astype(int) >= 25) & (V >= 85) & (S >= 30)
        
        # Blazer condition: inside the body area (Y in [700, 1400])
        # Where is skin?
        skin_ys, skin_xs = np.where(is_skin)
        for y, x in zip(skin_ys, skin_xs):
            if y not in max_skin_x_by_y or x > max_skin_x_by_y[y]:
                max_skin_x_by_y[y] = x

    cap.release()

    print("=== MAXIMUM X OF SKIN ACROSS ALL 32 FRAMES ===")
    for y in range(700, 1800, 50):
        print(f"Y={y}: max_skin_x = {max_skin_x_by_y.get(y, -1)}")

if __name__ == "__main__":
    check()
