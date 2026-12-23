"""
scripts/inspect_shoulder_all_frames.py — Inspect shoulder contour across all 32 frames.
"""
import cv2
import numpy as np

def inspect_all():
    cap_orig = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap_orig.set(cv2.CAP_PROP_POS_FRAMES, 60)
    
    cap_mp4 = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')

    print("=== INSPECTING SHOULDER (Y=700..850) ACROSS ALL 32 FRAMES ===")
    # Let's check for each frame:
    # Where does raw_alpha drop from 255 to 0?
    # Where does the actual blazer edge lie in the original image?
    # How does raw RVM treat the shoulder?
    
    for f_i in range(32):
        ret1, orig = cap_orig.read()
        ret2, mp4 = cap_mp4.read()
        if not ret1 or not ret2:
            break
            
        f_idx = 60 + f_i
        # Load raw_a and ref_a from checkpoint2d
        # (Let's check if saved, or compute)
        # In checkpoint2d, stills were saved for 0, 15, 31.
        # But let's check frames 0, 15, 31 first
        if f_i in [0, 15, 31]:
            raw_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_i:03d}_f{f_idx}_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
            ref_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_i:03d}_f{f_idx}_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)
            
            # Let's inspect the contour of the shoulder at Y = 700 to 850
            # Where is the edge (alpha crosses 128) for each Y in [700, 850]?
            edges_raw = []
            edges_ref = []
            edges_orig_grad = []
            
            gray = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY)
            # Compute horizontal Sobel gradient on gray
            sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            
            for y in range(700, 860, 10):
                r_raw = raw_a[y, 750:900]
                r_ref = ref_a[y, 750:900]
                
                # raw edge
                idx_raw = np.where(r_raw > 128)[0]
                e_raw = (idx_raw[-1] + 750) if len(idx_raw) > 0 else -1
                edges_raw.append(e_raw)
                
                # ref edge
                idx_ref = np.where(r_ref > 128)[0]
                e_ref = (idx_ref[-1] + 750) if len(idx_ref) > 0 else -1
                edges_ref.append(e_ref)
                
                # Gradient peak in range 800..850 (where blazer ends)
                # Blazer is dark, background is lighter wall, so dGray/dx > 0
                grad_slice = sobelx[y, 800:850]
                peak_x = np.argmax(grad_slice) + 800
                edges_orig_grad.append(peak_x)
                
            print(f"\nFrame {f_idx} (i={f_i}):")
            print("Y:              ", [y for y in range(700, 860, 10)])
            print("raw_a edge:     ", edges_raw)
            print("ref_a edge:     ", edges_ref)
            print("orig grad peak: ", edges_orig_grad)

    cap_orig.release()
    cap_mp4.release()

if __name__ == "__main__":
    inspect_all()
