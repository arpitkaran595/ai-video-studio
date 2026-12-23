"""
scripts/analyze_mp4_shoulder_details.py — Detailed analysis of shoulder crops.
"""
import cv2
import numpy as np

def analyze():
    # Frame 15 (Frame 75)
    mp4_crop = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/diag_mp4_frame_15_shoulder.png')
    orig_full = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    orig_crop = orig_full[650:1150, 750:1050]
    raw_a_crop = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)[650:1150, 750:1050]
    ref_a_crop = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)[650:1150, 750:1050]
    
    # Note in crop:
    # y=0 corresponds to Y=650
    # x=0 corresponds to X=750
    
    # Let's find pixels where:
    # 1. MP4 is very dark (V < 45 or BGR < 40) while orig_crop was NOT dark, or raw_a was > 0
    # 2. Refined alpha cut into raw_alpha: (raw_a_crop > 150) & (ref_a_crop < 100)
    cut_into_raw = (raw_a_crop > 150) & (ref_a_crop < 100)
    print(f"Pixels where ref_a < 100 but raw_a > 150: {np.sum(cut_into_raw)}")
    if np.sum(cut_into_raw) > 0:
        ys, xs = np.where(cut_into_raw)
        print(f"  Y range in full image: {ys.min()+650} to {ys.max()+650}")
        print(f"  X range in full image: {xs.min()+750} to {xs.max()+750}")

    # 3. Where did raw_alpha itself have low values or gaps inside the shoulder?
    # What are the coordinates of the shoulder in orig_crop?
    # In orig_crop, blazer has texture/color. Let's find where blazer is:
    # Let's inspect rows around the shoulder edge:
    print("\n--- Inspecting shoulder curve in orig vs raw_a vs ref_a ---")
    for y_crop in range(50, 300, 25): # Y from 700 to 950
        y_full = y_crop + 650
        # Along this row, where does the shoulder end in orig_crop?
        # Let's print x_crop from 40 to 120 (X from 790 to 870)
        row_orig = orig_crop[y_crop]
        row_raw = raw_a_crop[y_crop]
        row_ref = ref_a_crop[y_crop]
        row_mp4 = mp4_crop[y_crop]
        
        # Find where mp4 is dark vs light
        # Print transition
        print(f"\nY_full={y_full} (y_crop={y_crop}):")
        for x_crop in range(40, 110, 5):
            x_full = x_crop + 750
            print(f"  X_full={x_full}: orig_bgr={list(row_orig[x_crop])}, raw_a={row_raw[x_crop]}, ref_a={row_ref[x_crop]}, mp4_bgr={list(row_mp4[x_crop])}")

    # Now let's look at Y in [950, 1150] (y_crop in [300, 500]) - outer arm & chair:
    print("\n--- Inspecting outer arm & chair in Y_full 950 to 1150 ---")
    for y_crop in [300, 350, 400, 450, 490]:
        y_full = y_crop + 650
        row_orig = orig_crop[y_crop]
        row_raw = raw_a_crop[y_crop]
        row_ref = ref_a_crop[y_crop]
        row_mp4 = mp4_crop[y_crop]
        print(f"\nY_full={y_full}:")
        # Where is ref_a > 100?
        fg_xs = np.where(row_ref > 100)[0]
        if len(fg_xs) > 0:
            print(f"  Foreground X_full extends from {fg_xs.min()+750} to {fg_xs.max()+750}")
            # What are the pixels at the outer edge?
            max_x = fg_xs.max()
            for x_c in range(max_x - 30, min(max_x + 10, 300), 10):
                print(f"    X_full={x_c+750}: orig_bgr={list(row_orig[x_c])}, raw_a={row_raw[x_c]}, ref_a={row_ref[x_c]}, mp4_bgr={list(row_mp4[x_c])}")

if __name__ == "__main__":
    analyze()
