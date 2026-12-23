"""
scripts/inspect_mp4_shoulder.py — Extract shoulder & sleeve crops from MP4 across frames.
"""
import cv2
import numpy as np

def inspect():
    cap = cv2.VideoCapture('jobs/rough-cut-test-02/checkpoint2d_32frames/checkpoint2d_restored_composite_32frames.mp4')
    
    # Let's inspect frame 0 (f60), 5 (f65), 10 (f70), 15 (f75), 20 (f80), 25 (f85), 31 (f91)
    frames_to_check = [0, 5, 10, 15, 20, 25, 31]
    
    # Shoulder on viewer right: Y in [650, 1150], X in [750, 1050]
    # Let's look for pixels that look "black transparent-looking gap" or jagged
    for frame_idx in range(32):
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx in frames_to_check:
            # Save crop of viewer-right shoulder & sleeve: Y in [650, 1150], X in [750, 1050]
            crop = frame[650:1150, 750:1050]
            cv2.imwrite(f'jobs/rough-cut-test-02/checkpoint2d_32frames/diag_mp4_frame_{frame_idx:02d}_shoulder.png', crop)

    cap.release()
    print("Saved shoulder crops from MP4.")

if __name__ == "__main__":
    inspect()
