import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)

# Let's inspect the right shoulder area:
# Speaker's left shoulder is on viewer's right!
# But what about the speaker's right shoulder? It's on viewer's left (x: 100 to 400).
# Let's inspect what is on viewer's left (x: 100 to 350, y: 700 to 1100):
patch_vl = orig[700:1100, 100:350]
# And what is on viewer's right (x: 750 to 1050, y: 700 to 1100):
patch_vr = orig[700:1100, 750:1050]

# Let's sample points:
print("Viewer's left shoulder/chair (x=200, y=900): BGR =", orig[900, 200], "Alpha =", alpha[900, 200])
print("Viewer's left shoulder/chair (x=250, y=950): BGR =", orig[950, 250], "Alpha =", alpha[950, 250])
print("Viewer's left shoulder/chair (x=300, y=1000): BGR =", orig[1000, 300], "Alpha =", alpha[1000, 300])

print("Viewer's right shoulder/chair (x=850, y=900): BGR =", orig[900, 850], "Alpha =", alpha[900, 850])
print("Viewer's right shoulder/chair (x=900, y=950): BGR =", orig[950, 900], "Alpha =", alpha[950, 900])
print("Viewer's right shoulder/chair (x=950, y=1000): BGR =", orig[1000, 950], "Alpha =", alpha[1000, 950])

print("Bottom table center (x=540, y=1800): BGR =", orig[1800, 540], "Alpha =", alpha[1800, 540])
print("Bottom table left (x=300, y=1800): BGR =", orig[1800, 300], "Alpha =", alpha[1800, 300])
print("Bottom table right (x=800, y=1800): BGR =", orig[1800, 800], "Alpha =", alpha[1800, 800])
