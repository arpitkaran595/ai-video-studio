import onnxruntime as ort
import cv2
import numpy as np

session = ort.InferenceSession('assets/models/rvm_mobilenetv3_fp32.onnx', providers=['CPUExecutionProvider'])

cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
cap.set(cv2.CAP_PROP_POS_FRAMES, 75)
ret, frame = cap.read()
cap.release()

rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
src_tensor = (rgb.astype(np.float32) / 255.0).transpose(2, 0, 1)[None, ...]

for ratio in [0.25, 0.40, 0.50, 0.75]:
    rec = [np.zeros([1, 1, 1, 1], dtype=np.float32) for _ in range(4)]
    downsample = np.array([ratio], dtype=np.float32)
    fgr, pha, r1o, r2o, r3o, r4o = session.run(None, {
        'src': src_tensor, 'r1i': rec[0], 'r2i': rec[1], 'r3i': rec[2], 'r4i': rec[3], 'downsample_ratio': downsample
    })
    pha_2d = pha[0, 0]
    table_alpha = pha_2d[1800, 540]
    chair_alpha_r = pha_2d[1000, 950]
    chair_alpha_l = pha_2d[950, 250]
    hair_alpha = pha_2d[350, 540]
    print(f"Ratio {ratio:.2f}: Table={table_alpha:.2f}, Chair_R={chair_alpha_r:.2f}, Chair_L={chair_alpha_l:.2f}, Hair={hair_alpha:.2f}")
