import onnxruntime as ort
import cv2
import numpy as np

# Load RVM model
session = ort.InferenceSession('assets/models/rvm_mobilenetv3_fp32.onnx', providers=['CPUExecutionProvider'])

cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
# Seek to frame 60 and run through to frame 75 to keep recurrent state warm
cap.set(cv2.CAP_PROP_POS_FRAMES, 60)
rec = [np.zeros([1, 1, 1, 1], dtype=np.float32) for _ in range(4)]
downsample = np.array([0.25], dtype=np.float32)

for f_i in range(16): # 60 to 75
    ret, frame = cap.read()
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    src_tensor = (rgb.astype(np.float32) / 255.0).transpose(2, 0, 1)[None, ...]
    fgr, pha, r1o, r2o, r3o, r4o = session.run(None, {
        'src': src_tensor, 'r1i': rec[0], 'r2i': rec[1], 'r3i': rec[2], 'r4i': rec[3], 'downsample_ratio': downsample
    })
    rec = [r1o, r2o, r3o, r4o]

cap.release()

raw_pha = pha[0, 0]
raw_fgr = fgr[0].transpose(1, 2, 0)[:, :, ::-1]

print("Raw RVM pha at table center (1800, 540):", raw_pha[1800, 540])
print("Raw RVM pha at chair (1000, 950):", raw_pha[1000, 950])
print("Raw RVM pha at chair (950, 250):", raw_pha[950, 250])
print("Raw RVM pha at speaker face (550, 540):", raw_pha[550, 540])
print("Raw RVM pha at speaker jacket (1100, 540):", raw_pha[1100, 540])
print("Raw RVM pha at empty background (100, 100):", raw_pha[100, 100])
