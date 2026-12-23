"""
scripts/evaluate_comparison_metrics.py — Quantitatively verify 2D vs 2E shoulder and arm crops.
"""
import cv2
import numpy as np

def evaluate():
    orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_1_original.jpg')
    chk2d_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_3_refined_alpha.png', 0)
    proto2e_a = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/proto2e_f75_refined_alpha.png', 0)

    # 1. Outer arm chair zone: Y in [980, 1250], X in [980, 1080]
    zone_2d = chk2d_a[980:1250, 980:1080]
    zone_2e = proto2e_a[980:1250, 980:1080]

    print("=== CHAIR ZONE (Y in [980, 1250], X >= 980) ===")
    print(f"Checkpoint 2D chair pixels remaining: {np.sum(zone_2d > 128)}")
    print(f"Checkpoint 2E chair pixels remaining: {np.sum(zone_2e > 128)}")

    # 2. Check for row gaps in sleeve: Y in [980, 1150]
    gaps_2d = 0
    gaps_2e = 0
    for y in range(980, 1150):
        row_2d = chk2d_a[y]
        fg_2d = np.where(row_2d > 128)[0]
        if len(fg_2d) > 0 and (fg_2d.max() - fg_2d.min() + 1 != len(fg_2d)):
            gaps_2d += 1

        row_2e = proto2e_a[y]
        fg_2e = np.where(row_2e > 128)[0]
        if len(fg_2e) > 0 and (fg_2e.max() - fg_2e.min() + 1 != len(fg_2e)):
            gaps_2e += 1

    print("\n=== BLACK GAPS IN SLEEVE ROWS (Y in [980, 1150]) ===")
    print(f"Checkpoint 2D rows with internal gaps: {gaps_2d}")
    print(f"Checkpoint 2E rows with internal gaps: {gaps_2e}")

    # 3. Shoulder boundary smoothness: Y in [680, 880]
    # Calculate boundary variation dX/dY:
    edges_2d = []
    edges_2e = []
    for y in range(680, 880):
        fg_2d = np.where(chk2d_a[y, 750:900] > 128)[0]
        edges_2d.append(fg_2d[-1] if len(fg_2d) > 0 else 0)
        fg_2e = np.where(proto2e_a[y, 750:900] > 128)[0]
        edges_2e.append(fg_2e[-1] if len(fg_2e) > 0 else 0)

    # First derivative (jitter):
    jitter_2d = np.mean(np.abs(np.diff(edges_2d)))
    jitter_2e = np.mean(np.abs(np.diff(edges_2e)))
    max_jump_2d = np.max(np.abs(np.diff(edges_2d)))
    max_jump_2e = np.max(np.abs(np.diff(edges_2e)))

    print("\n=== SHOULDER BOUNDARY SMOOTHNESS (Y in [680, 880]) ===")
    print(f"Checkpoint 2D mean boundary variation dX/dY: {jitter_2d:.2f} px (max jump: {max_jump_2d} px)")
    print(f"Checkpoint 2E mean boundary variation dX/dY: {jitter_2e:.2f} px (max jump: {max_jump_2e} px)")

if __name__ == "__main__":
    evaluate()
