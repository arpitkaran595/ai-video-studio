import cv2
import numpy as np

cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
cap.set(cv2.CAP_PROP_POS_FRAMES, 60)

hand_extents = []

for f in range(32):
    ret, frame = cap.read()
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # Skin detector specifically tuned to the speaker's face/hand skin
    # We saw face skin has H in [5, 15], S in [40, 130], V in [110, 240]
    skin = (hsv[:, :, 0] >= 4) & (hsv[:, :, 0] <= 16) & (hsv[:, :, 1] >= 45) & (hsv[:, :, 1] <= 150) & (hsv[:, :, 2] >= 110)
    
    # Restrict to middle lower region where hands can be: x in [300, 800], y in [900, 1600]
    hand_skin = skin.copy()
    hand_skin[:900, :] = False
    hand_skin[1600:, :] = False
    hand_skin[:, :300] = False
    hand_skin[:, 800:] = False
    
    hy, hx = np.where(hand_skin)
    if len(hy) > 0:
        hand_extents.append({
            "frame": 60 + f,
            "y_min": int(np.min(hy)),
            "y_max": int(np.max(hy)),
            "x_min": int(np.min(hx)),
            "x_max": int(np.max(hx)),
            "count": len(hy)
        })

cap.release()

print(f"Detected hands in {len(hand_extents)} / 32 frames.")
y_mins = [e["y_min"] for e in hand_extents]
y_maxs = [e["y_max"] for e in hand_extents]
x_mins = [e["x_min"] for e in hand_extents]
x_maxs = [e["x_max"] for e in hand_extents]
print(f"Overall Hands Extent across 32 frames: Y=[{min(y_mins)}, {max(y_maxs)}], X=[{min(x_mins)}, {max(x_maxs)}]")
