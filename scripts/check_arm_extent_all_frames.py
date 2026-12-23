"""
scripts/check_arm_extent_all_frames.py — Check the maximum X extent of the sleeve across all 32 frames.
"""
import cv2
import numpy as np

def check_all_frames():
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 60)

    print("Checking sleeve boundary for all 32 frames (Y in [700, 1300])...")
    # For each frame:
    # Let's inspect where the sleeve ends:
    # Note: between sleeve and chair, there is a gap or transition
    for i in range(32):
        ret, frame = cap.read()
        if not ret:
            break
        f_idx = 60 + i
        
        # Check rows Y=750, 800, 850, 900, 950, 1000, 1050, 1100, 1150, 1200
        # In each row, find the edge of the sleeve:
        # Before X=960, the sleeve is present.
        # Where does the sleeve transition to wall (BGR > [115, 120, 125])?
        row_edges = {}
        for y in [750, 800, 850, 900, 950, 1000, 1050, 1100, 1150, 1200]:
            row = frame[y]
            # Scan X from 750 to 980:
            # When does it leave the sleeve?
            # At Y=750..900, sleeve ends at X <= 850
            # At Y=900..1000, sleeve ends at X <= 940
            # At Y=1000..1200, sleeve ends at X <= 970
            # Where is the first pixel with BGR > [115, 122, 130] after X=750?
            sleeve_x = 750
            for x in range(750, 980):
                b, g, r = row[x]
                if b > 118 and g > 125 and r > 132:
                    sleeve_x = x
                    break
            row_edges[y] = sleeve_x
            
        if i in [0, 8, 15, 23, 31]:
            print(f"Frame {f_idx:3d} (i={i:2d}): Y750={row_edges[750]}, Y800={row_edges[800]}, Y850={row_edges[850]}, Y900={row_edges[900]}, Y950={row_edges[950]}, Y1000={row_edges[1000]}, Y1050={row_edges[1050]}, Y1100={row_edges[1100]}, Y1150={row_edges[1150]}, Y1200={row_edges[1200]}")

    cap.release()

if __name__ == "__main__":
    check_all_frames()
