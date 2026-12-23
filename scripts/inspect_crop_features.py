"""
scripts/inspect_crop_features.py — Inspect shoulder boundary and outer arm chair features.
"""
import cv2
import numpy as np

def inspect():
    sh_crop = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_shoulder_boundary.png')
    arm_crop = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_outer_arm_chair.png')
    
    # In sh_crop: Y in [680, 880] (height 200), X in [780, 860] (width 80)
    # Let's inspect where the shoulder contour is:
    # At each row, where does the shoulder contour pass?
    print("--- Shoulder crop dimensions:", sh_crop.shape)
    print("--- Outer arm crop dimensions:", arm_crop.shape)

    # Let's also load the actual composite from MP4 for these two regions:
    cap = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 15)
    ret, mp4_f75 = cap.read()
    cap.release()

    mp4_sh = mp4_f75[680:880, 780:860]
    mp4_arm = mp4_f75[900:1200, 850:1080]

    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_mp4_shoulder.png', mp4_sh)
    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2d_32frames/crop_mp4_arm.png', mp4_arm)

    # Let's look at mp4_sh:
    # Where in mp4_sh are the pixels darker than the original image?
    # Or where did alpha cut into the shoulder?
    # In sh_crop: X=0 corresponds to X=780 in full image.
    # What does mp4_sh look like?
    # Let's compare orig vs mp4 for each row in shoulder crop:
    # Let's find rows where there are pixels that are dark in MP4 but were blazer in orig:
    hsv_orig = cv2.cvtColor(sh_crop, cv2.COLOR_BGR2HSV)
    hsv_mp4 = cv2.cvtColor(mp4_sh, cv2.COLOR_BGR2HSV)
    
    # Blazer in orig has V between 40 and 125, S between 50 and 130
    # Background in MP4 has V < 35 (the dark slate-indigo background has BGR ~ [38, 28, 24], V ~ 38)
    # If a pixel was blazer in orig (V in [40, 125]) but became background in MP4 (V < 35),
    # that means BLAZER WAS CLIPPED / CUT OFF!
    blazer_clipped = (hsv_orig[:, :, 2] >= 40) & (hsv_orig[:, :, 2] <= 125) & (hsv_mp4[:, :, 2] < 35) & (hsv_orig[:, :, 1] >= 40)
    print(f"Total blazer pixels in shoulder crop clipped to background: {np.sum(blazer_clipped)}")
    if np.sum(blazer_clipped) > 0:
        ys, xs = np.where(blazer_clipped)
        print(f"  Clipped blazer Y range: {ys.min()+680} to {ys.max()+680}")
        print(f"  Clipped blazer X range: {xs.min()+780} to {xs.max()+780}")
        for k in range(0, len(ys), max(1, len(ys)//10)):
            y_k, x_k = ys[k], xs[k]
            print(f"    Y={y_k+680}, X={x_k+780}: orig_bgr={list(sh_crop[y_k, x_k])}, mp4_bgr={list(mp4_sh[y_k, x_k])}")

    # Now let's check:
    # What about pixels where MP4 is dark (V < 45) right next to blazer?
    # Is there a dark gap or fringe?
    # Let's find where alpha was between 10 and 200 (semi-transparent transition):
    ref_a_sh = cv2.imread('jobs/rough-cut-test-02/checkpoint2d_32frames/chk2d_frame_015_f75_3_refined_alpha.png', cv2.IMREAD_GRAYSCALE)[680:880, 780:860]
    semi = (ref_a_sh > 10) & (ref_a_sh < 230)
    print(f"\nSemi-transparent pixels in shoulder crop: {np.sum(semi)}")
    if np.sum(semi) > 0:
        ys, xs = np.where(semi)
        print(f"  Semi-transparent Y range: {ys.min()+680} to {ys.max()+680}")
        print(f"  Semi-transparent X range: {xs.min()+780} to {xs.max()+780}")
        for k in range(0, len(ys), max(1, len(ys)//10)):
            y_k, x_k = ys[k], xs[k]
            print(f"    Y={y_k+680}, X={x_k+780}: alpha={ref_a_sh[y_k, x_k]}, orig_bgr={list(sh_crop[y_k, x_k])}, mp4_bgr={list(mp4_sh[y_k, x_k])}")

if __name__ == "__main__":
    inspect()
