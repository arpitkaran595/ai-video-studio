"""
scripts/diagnose_checkpoint2e.py — Detailed pixel-level diagnosis of shoulder and arm defects.
"""
import cv2
import numpy as np

def diagnose():
    # Load MP4 frame 15 (Frame 75 of sequence)
    cap = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 15)
    ret, mp4_f75 = cap.read()
    cap.release()

    # Load diagnostic stills for f75
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    raw_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
    ref_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)
    comp_depth = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_7_three_layer_composite.jpg')

    print(f"MP4 shape: {mp4_f75.shape if mp4_f75 is not None else None}")
    print(f"Orig shape: {orig.shape if orig is not None else None}")

    # Compare MP4 frame 15 with comp_depth
    if mp4_f75 is not None and comp_depth is not None:
        diff = np.mean(np.abs(mp4_f75.astype(float) - comp_depth.astype(float)))
        print(f"Mean diff between MP4 and comp_depth: {diff:.3f}")

    # Check shoulder region on viewer right:
    # Note: viewer-right shoulder is X in [750, 950], Y in [700, 1150]
    h, w = orig.shape[:2]
    diff_alpha = raw_a.astype(float) - ref_a.astype(float)
    y_grid, x_grid = np.ogrid[:h, :w]
    shoulder_roi = (y_grid >= 700) & (y_grid <= 1150) & (x_grid >= 750) & (x_grid <= 950)
    removed_in_shoulder = (diff_alpha > 50) & shoulder_roi

    print(f"Pixels with alpha reduced by >50 in shoulder region: {np.sum(removed_in_shoulder)}")

    orig_hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
    H, S, V = cv2.split(orig_hsv)

    ys, xs = np.where(removed_in_shoulder)
    if len(ys) > 0:
        print(f"Y range of removed: {ys.min()} to {ys.max()}")
        print(f"X range of removed: {xs.min()} to {xs.max()}")
        print(f"Mean V of removed: {np.mean(V[ys, xs]):.1f}, min V: {np.min(V[ys, xs])}, max V: {np.max(V[ys, xs])}")
        print(f"Mean S of removed: {np.mean(S[ys, xs]):.1f}, min S: {np.min(S[ys, xs])}, max S: {np.max(S[ys, xs])}")

    # Now let's inspect row by row from Y=750 to 950
    # Let's inspect what the true boundary between blazer and background is!
    print("\n--- Row-by-row profile at Y=750, 780, 800, 820, 850, 880, 900 ---")
    for test_y in [750, 780, 800, 820, 850, 880, 900]:
        row_bgr = orig[test_y]
        row_v = V[test_y]
        row_raw_a = raw_a[test_y]
        row_ref_a = ref_a[test_y]

        # Let's see where raw_a > 128
        raw_fg = np.where(row_raw_a > 128)[0]
        ref_fg = np.where(row_ref_a > 128)[0]
        raw_max_x = raw_fg[-1] if len(raw_fg) > 0 else -1
        ref_max_x = ref_fg[-1] if len(ref_fg) > 0 else -1

        print(f"Y={test_y}: raw_max_x={raw_max_x}, ref_max_x={ref_max_x}, diff={raw_max_x - ref_max_x}")
        # Let's print pixel details around ref_max_x and raw_max_x
        start_x = min(ref_max_x, raw_max_x) - 10
        end_x = max(ref_max_x, raw_max_x) + 10
        print(f"  Pixel inspection around boundary for Y={test_y} (X from {start_x} to {end_x}):")
        for x in range(start_x, end_x + 1, 3):
            print(f"    X={x:3d}: BGR={list(row_bgr[x])}, V={row_v[x]:3d}, raw_a={row_raw_a[x]:3d}, ref_a={row_ref_a[x]:3d}")

if __name__ == "__main__":
    diagnose()
