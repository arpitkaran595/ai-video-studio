"""
scripts/inspect_internal_row_gaps.py — Find the exact coordinates of internal row gaps.
"""
import cv2
import numpy as np

def inspect_gaps():
    a_f75 = cv2.imread('jobs/rough-cut-test-02/checkpoint2e_32frames/chk2e_frame_015_f75_3_refined_alpha.png', 0)
    
    print("=== INSPECTING ROW GAPS IN FRAME 75 ===")
    for y in range(700, 1400, 10):
        row = a_f75[y]
        fg = np.where(row > 128)[0]
        if len(fg) > 0:
            span = fg.max() - fg.min() + 1
            if span != len(fg):
                # Where is the gap?
                # Find runs of 0 between fg.min() and fg.max()
                gap_runs = []
                in_gap = False
                g_start = 0
                for x in range(fg.min(), fg.max() + 1):
                    if row[x] <= 128:
                        if not in_gap:
                            in_gap = True
                            g_start = x
                    else:
                        if in_gap:
                            in_gap = False
                            gap_runs.append((g_start, x - 1, x - g_start))
                if in_gap:
                    gap_runs.append((g_start, fg.max(), fg.max() - g_start + 1))
                print(f"Y={y:4d}: span={span:4d}, num_fg={len(fg):4d}, gaps={gap_runs}")

if __name__ == "__main__":
    inspect_gaps()
