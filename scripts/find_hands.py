import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
h, w = orig.shape[:2]

# Let's inspect where skin is:
# In frame 75, where are the speaker's hands?
# In HSV:
# Face skin is around (H: 5-20, S: 40-140, V: 160-240)
face_skin = orig[450:700, 450:650]
face_hsv = hsv[450:700, 450:650]
print("Face skin Mean HSV:", np.mean(face_hsv, axis=(0,1)))
print("Face skin Mean BGR:", np.mean(face_skin, axis=(0,1)))

# Let's find skin in the lower body (y > 900):
# Use face skin color distribution as reference!
face_h_mean, face_s_mean, face_v_mean = np.mean(face_hsv, axis=(0,1))
# Find pixels matching face skin within range:
skin_cand = (
    (hsv[:, :, 0] >= max(0, face_h_mean - 10)) & (hsv[:, :, 0] <= face_h_mean + 10) &
    (hsv[:, :, 1] >= 30) & (hsv[:, :, 1] <= 180) &
    (hsv[:, :, 2] >= 100) & (hsv[:, :, 2] <= 255)
)

# Look at y > 1000
hands_y, hands_x = np.where(skin_cand & (np.arange(h)[:, None] > 1000))
print(f"Hands candidate pixels: {len(hands_y)}")
if len(hands_y) > 0:
    print(f"Hands X range: [{np.min(hands_x)}, {np.max(hands_x)}], Y range: [{np.min(hands_y)}, {np.max(hands_y)}]")

# Let's save an image showing the skin candidates and dark blazer candidates
annotated = orig.copy()
annotated[skin_cand] = [0, 255, 0] # Green for skin
cv2.imwrite('jobs/rough-cut-test-02/checkpoint2_32frames/diag_skin_detection.jpg', annotated)
print("Saved diag_skin_detection.jpg")
