"""
scripts/inspect_shoulder_defects.py — Inspect shoulder & outer arm across frames 60, 75, 91.
"""
import cv2
import numpy as np

def inspect():
    for f_name, frame_idx in [("f60", 0), ("f75", 15), ("f91", 31)]:
        cap = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, mp4_frame = cap.read()
        cap.release()

        raw_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{frame_idx:03d}_{f_name}_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
        ref_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{frame_idx:03d}_{f_name}_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)
        orig = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{frame_idx:03d}_{f_name}_1_original.jpg')

        print(f"\n================ FRAME {f_name} (index {frame_idx}) ================")
        # Let's inspect Y from 700 to 1200 on viewer right (X from 750 to 1050)
        # 1. Let's find where raw_a > 200 vs ref_a
        # 2. Let's find where raw_a has alpha between 20 and 200
        # 3. Where is the chair in original?
        # In original frame, what is the chair?
        # Let's check Y in [900, 1200]
        for y in [720, 760, 800, 840, 880, 920, 960, 1000, 1040, 1080, 1120]:
            r_raw = raw_a[y]
            r_ref = ref_a[y]
            bgr = orig[y]
            
            # Where does raw_a transition?
            raw_high = np.where(r_raw >= 200)[0]
            raw_edge = raw_high[-1] if len(raw_high) > 0 else -1
            
            ref_high = np.where(r_ref >= 200)[0]
            ref_edge = ref_high[-1] if len(ref_high) > 0 else -1
            
            # Where is ref > 20
            ref_any = np.where(r_ref > 20)[0]
            ref_max = ref_any[-1] if len(ref_any) > 0 else -1
            
            # Where is raw > 20
            raw_any = np.where(r_raw > 20)[0]
            raw_max = raw_any[-1] if len(raw_any) > 0 else -1

            print(f"Y={y:4d} | raw_edge(>=200)={raw_edge:4d}, ref_edge(>=200)={ref_edge:4d} | raw_max(>20)={raw_max:4d}, ref_max(>20)={ref_max:4d}")

if __name__ == "__main__":
    inspect()
