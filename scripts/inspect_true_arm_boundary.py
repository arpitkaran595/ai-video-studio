"""
scripts/inspect_true_arm_boundary.py — Determine exact physical boundary of arm vs chair.
"""
import cv2
import numpy as np

def inspect_boundary():
    # Load original frames 60, 75, 91
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)
    ret, f60 = cap.read()
    cap.set(cv2.CAP_PROP_POS_FRAMES, 75)
    ret, f75 = cap.read()
    cap.set(cv2.CAP_PROP_POS_FRAMES, 91)
    ret, f91 = cap.read()
    cap.release()

    # Let's inspect rows Y = 900, 950, 1000, 1050, 1100, 1150, 1200, 1250, 1300
    # In each row, where is the sleeve edge?
    # Let's look at the color and texture of the sleeve vs the chair:
    # Let's print out the BGR and texture across X=800 to 1080 for f75
    print("=== INSPECTING ROW-BY-ROW FOR F75 ===")
    for y in [920, 950, 980, 1000, 1020, 1050, 1080, 1100, 1150, 1200, 1250]:
        row = f75[y]
        # In this row, where is the body?
        # Let's print BGR every 10 pixels from X=800 to 1000
        print(f"\nY={y}:")
        row_str = " ".join([f"X{x}:{row[x, 0]},{row[x, 1]},{row[x, 2]}" for x in range(820, 1040, 20)])
        print(row_str)

if __name__ == "__main__":
    inspect_boundary()
