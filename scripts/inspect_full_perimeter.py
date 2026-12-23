"""
scripts/inspect_full_perimeter.py — Scan entire subject perimeter for jaggedness, gaps, and chair fragments.
"""
import cv2
import numpy as np

def scan_perimeter():
    for f_idx, frame_name in [(0, "f60"), (15, "f75"), (31, "f91")]:
        full_f_idx = 60 + f_idx
        ref_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{frame_name}_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)
        raw_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{frame_name}_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
        orig = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{frame_name}_1_original.jpg')
        cap = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ret, mp4 = cap.read()
        cap.release()

        print(f"\n==================== SCANNING FRAME {frame_name} ====================")
        # Find contours of ref_a > 128
        ret, thresh = cv2.threshold(ref_a, 128, 255, cv2.THRESH_BINARY)
        contours, hierarchy = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        
        print(f"Number of external contours: {len(contours)}")
        for c_i, c in enumerate(contours):
            area = cv2.contourArea(c)
            if area > 1000:
                print(f"  Contour {c_i}: area={area:.0f}, bounding box={cv2.boundingRect(c)}")
            else:
                # Small islands! These are floating fragments!
                bx, by, bw, bh = cv2.boundingRect(c)
                print(f"  ISLAND/FRAGMENT Contour {c_i}: area={area:.0f}, box=({bx}, {by}, {bw}, {bh})")

        # Now let's inspect the right perimeter (viewer-right: X > 700) row by row from Y=650 to 1400:
        print("\nViewer-right boundary trace (Y from 650 to 1250):")
        prev_x = None
        for y in range(650, 1250, 15):
            row_a = ref_a[y]
            # Find all segments where row_a > 128
            fg_indices = np.where(row_a > 128)[0]
            if len(fg_indices) == 0:
                print(f"  Y={y:4d}: NO FOREGROUND")
                continue
            
            # Check for gaps inside foreground row!
            min_x = fg_indices.min()
            max_x = fg_indices.max()
            span = max_x - min_x + 1
            num_fg = len(fg_indices)
            
            # If span != num_fg, there are GAPS inside this row!
            gaps = []
            if span != num_fg:
                # find gap intervals
                is_fg = np.zeros(span, dtype=bool)
                is_fg[fg_indices - min_x] = True
                gap_starts = np.where(~is_fg[:-1] & is_fg[1:])[0] + min_x + 1
                gap_ends = np.where(is_fg[:-1] & ~is_fg[1:])[0] + min_x
                # let's find the 0 runs
                zero_runs = []
                in_gap = False
                g_start = 0
                for x_c in range(min_x, max_x + 1):
                    if row_a[x_c] <= 128:
                        if not in_gap:
                            in_gap = True
                            g_start = x_c
                    else:
                        if in_gap:
                            in_gap = False
                            zero_runs.append((g_start, x_c - 1, x_c - g_start))
                if in_gap:
                    zero_runs.append((g_start, max_x, max_x - g_start + 1))
                gaps = zero_runs

            delta_x = (max_x - prev_x) if prev_x is not None else 0
            prev_x = max_x
            
            gap_str = f" | GAPS: {gaps}" if len(gaps) > 0 else ""
            print(f"  Y={y:4d}: min_x={min_x:4d}, max_x={max_x:4d}, delta_max={delta_x:+4d}{gap_str}")

if __name__ == "__main__":
    scan_perimeter()
