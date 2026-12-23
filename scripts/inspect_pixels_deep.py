"""
scripts/inspect_pixels_deep.py — Deep inspection of shoulder, sleeve, and chair pixels.
"""
import cv2
import numpy as np

def inspect_deep():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
    ref_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)
    mp4_cap = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')
    mp4_cap.set(cv2.CAP_PROP_POS_FRAMES, 15)
    ret, mp4_f75 = mp4_cap.read()
    mp4_cap.release()

    hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
    H, S, V = cv2.split(hsv)
    gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)

    print("=== INSPECTING Y=1040 to 1120 (CHAIR REGION) ===")
    for y in [1020, 1040, 1060, 1080, 1100]:
        print(f"\n--- Row Y={y} ---")
        # Where is the sleeve and where is the chair?
        # Let's see pixels from X=800 to 1079
        # What is the raw alpha?
        raw_row = raw_a[y]
        ref_row = ref_a[y]
        print(f"raw_a > 100 range: {np.where(raw_row > 100)[0].min()} to {np.where(raw_row > 100)[0].max()}")
        print(f"ref_a > 100 range: {np.where(ref_row > 100)[0].min()} to {np.where(ref_row > 100)[0].max()}")
        
        # Sample pixels across this row
        for x in [850, 880, 900, 920, 940, 960, 980, 1000, 1020, 1040, 1060]:
            print(f"  X={x}: BGR={list(orig[y, x])}, V={V[y, x]}, S={S[y, x]}, gray={gray[y, x]}, raw_a={raw_row[x]}, ref_a={ref_row[x]}")

    print("\n=== INSPECTING SHOULDER Y=700 to 850 ===")
    # Look at the outer boundary of the shoulder:
    # Where does the shoulder end in the original camera image?
    # What are the pixels in the camera image?
    for y in [720, 750, 770, 790, 810, 830]:
        print(f"\n--- Shoulder Row Y={y} ---")
        # Let's inspect from X=780 to 860
        for x in range(790, 850, 2):
            print(f"  X={x}: BGR={list(orig[y, x])}, V={V[y, x]}, S={S[y, x]}, gray={gray[y, x]}, raw_a={raw_a[y, x]}, ref_a={ref_a[y, x]}, mp4_bgr={list(mp4_f75[y, x])}")

if __name__ == "__main__":
    inspect_deep()
