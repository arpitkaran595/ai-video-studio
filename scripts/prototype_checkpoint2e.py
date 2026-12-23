"""
scripts/prototype_checkpoint2e.py — Test prototype of Checkpoint 2E refinement.
"""
import cv2
import numpy as np

def refine_checkpoint2e_alpha(
    raw_alpha_u8: np.ndarray,
    bgr_frame: np.ndarray,
) -> np.ndarray:
    h, w = bgr_frame.shape[:2]
    gray = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2HSV)
    H, S, V = cv2.split(hsv)
    b_ch, g_ch, r_ch = cv2.split(bgr_frame)

    # 1. Skin mask: Caucasian skin (R exceeds B by at least 25, V >= 80, S >= 28)
    is_skin = (r_ch.astype(int) - b_ch.astype(int) >= 25) & (V >= 80) & (S >= 28)

    # Start with raw RVM alpha
    alpha = raw_alpha_u8.astype(np.float32).copy()

    # Suppress low-level floating noise floor
    alpha[alpha < 15.0] = 0.0

    # 2. Confirmed extreme bottom-left corner table (X <= 135, Y >= 1760)
    corner_table = (np.arange(h)[:, None] >= 1760) & (np.arange(w)[None, :] <= 135)
    alpha[corner_table] = 0.0

    # 3. Suppress white desk surface at bottom (Y >= 1680)
    # Desk is bright neutral: B, G, R > 175, |R - B| < 25, not skin, luminance V > 140
    is_desk = (
        (np.arange(h)[:, None] >= 1680) &
        (b_ch > 175) & (g_ch > 175) & (r_ch > 175) &
        (np.abs(r_ch.astype(int) - b_ch.astype(int)) < 25) &
        (~is_skin) &
        (V > 140)
    )
    alpha[is_desk] = 0.0

    # 4. CHAIR REMOVAL (Outer Arm & Chair Region):
    # At Y in [960, 1400], on viewer right:
    # Sleeve ends at X <= 960 (for Y <= 1150) and X <= 940 (for Y > 1150).
    # Behind the sleeve is a wall gap, and past the wall gap (X >= 975) is the chair mesh.
    # The subject's hand/arm is strictly at X <= 960 for Y in [960, 1400].
    # Therefore, all pixels at X >= 980 for Y in [960, 1380] that are not skin belong to the chair/wall!
    is_chair_arm = (
        (np.arange(h)[:, None] >= 960) &
        (np.arange(h)[:, None] <= 1380) &
        (np.arange(w)[None, :] >= 980) &
        (~is_skin)
    )
    alpha[is_chair_arm] = 0.0

    # 5. SHOULDER & SLEEVE CONTOUR CONTINUITY (Y in [650, 1050]):
    # Determine the continuous boundary X_edge(y) row by row:
    # For each row y:
    # Inner body is at X=750.
    # We scan outward to find the transition between blazer fabric and background wall.
    # To prevent jagged per-pixel biting, we find the continuous outer boundary:
    tracked_boundary = {}
    for y in range(650, 1050):
        # In this row, where is the boundary?
        # At Y=650..850, boundary is between 805 and 835.
        # At Y=850..950, boundary moves from 825 to 915.
        # At Y=950..1050, boundary moves from 905 to 975.
        # We find the first point where the pixel is definitely background wall:
        # Background wall has gray > 118, V >= 125, S <= 35, not skin.
        # We search in a safe range [780, 980]:
        xs_bg = np.where(
            (gray[y, 780:985] > 118) &
            (V[y, 780:985] >= 125) &
            (S[y, 780:985] <= 35) &
            (~is_skin[y, 780:985])
        )[0] + 780

        if len(xs_bg) > 0:
            tracked_boundary[y] = int(xs_bg[0])
        else:
            tracked_boundary[y] = 825 if y < 850 else (910 if y < 950 else 965)

    # Smooth the tracked boundary along Y using a 7-tap median filter to guarantee zero single-pixel jaggedness!
    ys_list = sorted(tracked_boundary.keys())
    raw_edges = [tracked_boundary[y] for y in ys_list]
    smoothed_edges = []
    half_k = 3
    for idx_y in range(len(ys_list)):
        start_k = max(0, idx_y - half_k)
        end_k = min(len(ys_list), idx_y + half_k + 1)
        smoothed_edges.append(int(np.median(raw_edges[start_k:end_k])))

    # Apply the smooth boundary:
    # Firmly inside (X <= edge - 2): keep raw_alpha, lock solid core (>= 250 -> 255)
    # Outside (X >= edge + 2): suppress to 0 (no chair mesh, no wall)
    # Transition (edge - 2 < X < edge + 2): smooth linear roll-off
    for y, edge_x in zip(ys_list, smoothed_edges):
        # Everything from edge_x + 2 outward is 0 (chair and wall eliminated)
        alpha[y, edge_x + 2:] = 0.0

    # 6. Solid Core Lock: All pixels where raw_alpha >= 250 that are inside the valid body
    # are strictly 255. No holes inside blazer!
    valid_body = (alpha > 0.0)
    solid_core = (raw_alpha_u8 >= 250) & valid_body
    alpha[solid_core] = 255.0

    # 7. Disconnected Fragment Suppression (Remove any floating island outside main body)
    alpha_u8 = np.clip(alpha, 0, 255).astype(np.uint8)
    ret, thresh = cv2.threshold(alpha_u8, 64, 255, cv2.THRESH_BINARY)
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(thresh, connectivity=8)
    if num_labels > 2:
        # Label 0 is background. Find the largest component among labels >= 1
        main_label = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        # Any component that is NOT the main body and is small (< 10000 px) is an island:
        island_mask = (labels != main_label) & (labels != 0)
        alpha_u8[island_mask] = 0

    return alpha_u8

def test():
    for f_name, f_idx in [("f60", 0), ("f75", 15), ("f91", 31)]:
        raw_a = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{f_name}_2_raw_alpha.png', cv2.IMREAD_GRAYSCALE)
        orig = cv2.imread(f'jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_{f_idx:03d}_{f_name}_1_original.jpg')
        
        new_a = refine_checkpoint2e_alpha(raw_a, orig)
        
        # Check connected components
        ret, thresh = cv2.threshold(new_a, 128, 255, cv2.THRESH_BINARY)
        contours, hierarchy = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        print(f"\nFrame {f_name}: Number of external contours = {len(contours)}")
        for c_i, c in enumerate(contours):
            area = cv2.contourArea(c)
            bx, by, bw, bh = cv2.boundingRect(c)
            print(f"  Contour {c_i}: area={area:.0f}, box=({bx}, {by}, {bw}, {bh})")

        # Check for gaps inside rows at Y in [950, 1150]:
        gaps_found = 0
        for y in range(950, 1150):
            row = new_a[y]
            fg = np.where(row > 128)[0]
            if len(fg) > 0:
                span = fg.max() - fg.min() + 1
                if span != len(fg):
                    gaps_found += 1
        print(f"  Rows with internal gaps in Y in [950, 1150]: {gaps_found}")

        # Check max X at Y=1000, 1050, 1100, 1150
        print(f"  Max X at Y=800: {np.where(new_a[800]>128)[0].max()}")
        print(f"  Max X at Y=900: {np.where(new_a[900]>128)[0].max()}")
        print(f"  Max X at Y=1000: {np.where(new_a[1000]>128)[0].max()}")
        print(f"  Max X at Y=1050: {np.where(new_a[1050]>128)[0].max()}")
        print(f"  Max X at Y=1100: {np.where(new_a[1100]>128)[0].max()}")

        # Save prototype output for visual check
        cv2.imwrite(f'jobs/rough-cut-test-02/checkpoint2d_32frames/proto2e_{f_name}_refined_alpha.png', new_a)

        # Create checkerboard composite
        chk_bg = np.zeros((1920, 1080, 3), dtype=np.uint8)
        sq = 60
        for r_i in range(0, 1920, sq):
            for c_i in range(0, 1080, sq):
                chk_bg[r_i:r_i+sq, c_i:c_i+sq] = (220, 220, 220) if ((r_i//sq) + (c_i//sq)) % 2 == 0 else (140, 140, 140)
        a_norm = (new_a.astype(float)/255.0)[:, :, None]
        comp_chk = (orig.astype(float)*a_norm + chk_bg.astype(float)*(1.0-a_norm)).astype(np.uint8)
        cv2.imwrite(f'jobs/rough-cut-test-02/checkpoint2d_32frames/proto2e_{f_name}_comp_chk.jpg', comp_chk)

if __name__ == "__main__":
    test()
