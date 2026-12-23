import cv2
from pathlib import Path

vid_path = Path("jobs/rough-cut-test-02/temp_base_v10_cinematic.mp4")
cap = cv2.VideoCapture(str(vid_path))
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

# Frame at 15.5s
cap.set(cv2.CAP_PROP_POS_FRAMES, int(15.5 * fps))
ret, frame = cap.read()
if ret:
    out_path = Path("jobs/rough-cut-test-02/diag_temp_base_f15s.jpg")
    cv2.imwrite(str(out_path), frame)
    print(f"Extracted frame at 15.5s to {out_path.name}")
else:
    print("Could not read frame")
cap.release()
