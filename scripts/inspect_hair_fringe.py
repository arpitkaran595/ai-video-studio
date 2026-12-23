import cv2
import numpy as np

# Load raw frame and raw fgr from the previous run
cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
cap.set(cv2.CAP_PROP_POS_FRAMES, 75)
ret, frame = cap.read()
cap.release()

# In Checkpoint 2 compositing:
# Look at scripts/prototype_checkpoint2_compositing.py:
# Line 213:
# fgr_bgr = (np.clip(fgr[0].transpose(1, 2, 0), 0.0, 1.0) * 255.0)[:, :, ::-1].astype(np.uint8)
# final_composite = (fgr_bgr.astype(np.float32) * alpha_norm + layer1_with_layer2 * (1.0 - alpha_norm))

# What is the color of the original wall/background behind the speaker's hair?
# Let's inspect the original background color near the hair (e.g. y=300, x=350 or y=300, x=700):
print("Original background color near hair (300, 350): BGR =", frame[300, 350], "RGB =", frame[300, 350][::-1])
print("Original background color near hair (300, 700): BGR =", frame[300, 700], "RGB =", frame[300, 700][::-1])

# Look at the RGB values of that background!
# What are they?
# If the original wall is warm/yellowish/orange (e.g. RGB [210, 185, 160] or yellowish indoor lighting),
# and the hair pixels have partial transparency (alpha ~ 0.5),
# RVM's predicted fgr network tries to decontaminate foreground color:
# But if fgr still contains the warm background color from the original room lighting,
# or when fgr is blended over the slate-indigo background, the warm background color from the raw plate creates a reddish/yellowish fringe!
# Let's check fgr at y: 320-400 around the hair!
