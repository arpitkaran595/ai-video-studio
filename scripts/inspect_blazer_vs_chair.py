import cv2
import numpy as np

orig = cv2.imread('jobs/rough-cut-test-02/checkpoint2_32frames/frame_015_f75_1_original.jpg')
hsv = cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)
H, S, V = cv2.split(hsv)

# Center of torso (blazer chest): x in [450, 650], y in [900, 1300]
blazer_chest_v = V[900:1300, 450:650]
print(f"Blazer chest V mean: {np.mean(blazer_chest_v):.1f}, min: {np.min(blazer_chest_v)}, max: {np.max(blazer_chest_v)}, p90: {np.percentile(blazer_chest_v, 90):.1f}")

# Left sleeve (speaker's right arm): x in [300, 420], y in [950, 1250]
sleeve_l_v = V[950:1250, 300:420]
print(f"Left sleeve V mean: {np.mean(sleeve_l_v):.1f}, min: {np.min(sleeve_l_v)}, max: {np.max(sleeve_l_v)}, p90: {np.percentile(sleeve_l_v, 90):.1f}")

# Right sleeve (speaker's left arm): x in [700, 820], y in [950, 1250]
sleeve_r_v = V[950:1250, 700:820]
print(f"Right sleeve V mean: {np.mean(sleeve_r_v):.1f}, min: {np.min(sleeve_r_v)}, max: {np.max(sleeve_r_v)}, p90: {np.percentile(sleeve_r_v, 90):.1f}")

# Chair on viewer left: x in [150, 270], y in [950, 1250]
chair_l_v = V[950:1250, 150:270]
print(f"Chair left V mean: {np.mean(chair_l_v):.1f}, min: {np.min(chair_l_v)}, max: {np.max(chair_l_v)}, p10: {np.percentile(chair_l_v, 10):.1f}")

# Chair on viewer right: x in [850, 1000], y in [950, 1250]
chair_r_v = V[950:1250, 850:1000]
print(f"Chair right V mean: {np.mean(chair_r_v):.1f}, min: {np.min(chair_r_v)}, max: {np.max(chair_r_v)}, p10: {np.percentile(chair_r_v, 10):.1f}")
