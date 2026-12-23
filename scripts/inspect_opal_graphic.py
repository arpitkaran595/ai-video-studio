"""
scripts/inspect_opal_graphic.py
"""
import cv2
import numpy as np

def inspect():
    img = cv2.imread('assets/graphics/broll_fire_opal.png', cv2.IMREAD_UNCHANGED)
    b, g, r, a = cv2.split(img)
    print("Mean RGB:", np.mean(r[a > 100]), np.mean(g[a > 100]), np.mean(b[a > 100]))
    # Save a preview on white and checkerboard to see what it is
    chk = np.zeros((540, 540, 3), dtype=np.uint8)
    sq = 30
    for r_i in range(0, 540, sq):
        for c_i in range(0, 540, sq):
            chk[r_i:r_i+sq, c_i:c_i+sq] = (220, 220, 220) if ((r_i//sq)+(c_i//sq))%2 == 0 else (160, 160, 160)
    a_norm = (a.astype(float)/255.0)[:, :, None]
    comp = (img[:, :, :3].astype(float)*a_norm + chk.astype(float)*(1.0-a_norm)).astype(np.uint8)
    cv2.imwrite('jobs/rough-cut-test-02/checkpoint2e_32frames/inspect_broll_fire_opal.png', comp)
    print("Saved inspect_broll_fire_opal.png")

if __name__ == "__main__":
    inspect()
