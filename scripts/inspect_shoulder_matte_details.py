"""
scripts/inspect_shoulder_matte_details.py — Inspect raw vs refined alpha along the shoulder edge.
"""
import cv2
import numpy as np

def inspect():
    for f_name, f_idx in [("f60", 0), ("f75", 15), ("f91", 31)]:
        raw_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{f_name}_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
        ref_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{f_name}_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)
        orig = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{f_name}_1_original.jpg')

        print(f"\n=================== FRAME {f_name} SHOULDER MATTE ===================")
        # Check rows Y from 680 to 920:
        # In each row, what is raw_a vs ref_a around the boundary (X from 800 to 860)?
        for y in range(680, 920, 20):
            row_raw = raw_a[y, 800:855]
            row_ref = ref_a[y, 800:855]
            row_bgr = orig[y, 800:855]
            
            # Where are differences?
            diff = row_raw.astype(int) - row_ref.astype(int)
            non_zero = np.where(diff != 0)[0]
            if len(non_zero) > 0:
                print(f"Y={y}: {len(non_zero)} pixels modified in X in [800, 855]:")
                for k in non_zero:
                    x = 800 + k
                    print(f"   X={x}: raw_a={row_raw[k]}, ref_a={row_ref[k]}, BGR={list(row_bgr[k])}")
            else:
                print(f"Y={y}: 0 pixels modified (identical to raw_a)")

if __name__ == "__main__":
    inspect()
