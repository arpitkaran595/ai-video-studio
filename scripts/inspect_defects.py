import cv2
import numpy as np

comp = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_6_three_layer_composite.jpg')
orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
alpha = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_2_alpha_matte.png', cv2.IMREAD_GRAYSCALE)

# Look at the composite at the bottom edge (y=1700 to 1920):
# In the composite, what color is at y=1800, x=540?
print("Composite color at bottom (1800, 540): BGR =", comp[1800, 540])
print("Original color at bottom (1800, 540): BGR =", orig[1800, 540])
# Look: comp[1800, 540] == orig[1800, 540]!
# The entire original table from y=1400 to 1920 was composited onto the output because alpha was 255!

# Look at the chair at x=950, y=1000:
print("Composite color at chair (1000, 950): BGR =", comp[1000, 950])
print("Original color at chair (1000, 950): BGR =", orig[1000, 950])
# The grey chair at x=950, y=1000 was also completely composited onto the output because alpha was 255!

# And look at x=250, y=950 (left of torso):
print("Composite color at left chair (950, 250): BGR =", comp[950, 250])
print("Original color at left chair (950, 250): BGR =", orig[950, 250])
# The left chair was also completely composited!
