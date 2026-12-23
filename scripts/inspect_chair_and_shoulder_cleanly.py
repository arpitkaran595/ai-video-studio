"""
scripts/inspect_chair_and_shoulder_cleanly.py
"""
import cv2
import numpy as np

def run():
    cap = cv2.VideoCapture('media/test_inputs/rough_cut_test.mp4')
    cap.set(cv2.CAP_PROP_POS_FRAMES, 75)
    ret, f75 = cap.read()
    cap.release()

    # What is at Y=850, X=1047?
    print(f"Y=850, X=1047: BGR={list(f75[850, 1047])}")
    # In background, there is a plant or wooden picture frame on the wall:
    # Notice at Y=850, X=1040..1060:
    for x in range(1035, 1060, 5):
        print(f"  Y=850, X={x}: BGR={list(f75[850, x])}")

    # Now let's examine the chair at Y in [950, 1300]:
    # What is the chair?
    # Behind the speaker, at the right edge of the frame:
    # There is an office chair.
    # What are the coordinates of the chair?
    # At Y=950: wall is at X in [920, 1080].
    # At Y=1000: wall is at X in [940, 970], then chair starts at X ~ 972!
    # At Y=1050: sleeve is at X <= 960. Gap/wall is at X in [965, 990]. Chair is at X >= 995!
    # At Y=1100: sleeve is at X <= 960. Gap/wall is at X in [965, 990]. Chair is at X >= 995!
    # At Y=1150: sleeve is at X <= 960. Gap/wall is at X in [965, 990]. Chair is at X >= 995!
    # At Y=1200: sleeve is at X <= 965. Gap/wall is at X in [970, 995]. Chair is at X >= 1000!
    # At Y=1300: arm/hand is at X <= 930. Chair is at X >= 970!
    # At Y=1400: hand is at X <= 930. Chair is at X >= 970!
    # At Y=1500: hand is at X <= 960. Chair is at X >= 970!
    # At Y=1600: hand is at X <= 980. Chair/desk is at X >= 990!
    print("\n--- Inspecting gap between sleeve and chair for Y in [1020, 1250] ---")
    for y in [1020, 1050, 1080, 1100, 1150, 1200, 1250]:
        row = f75[y]
        # Find sleeve edge: scanning from X=800 outward:
        # Sleeve has texture/color of blazer. Where does blazer end?
        # Blazer at Y=1020..1150 has V <= 125.
        # Wall in the gap has V > 125 and S <= 30.
        # Chair past the gap has chair mesh pattern.
        # Let's print out the exact columns:
        vals = []
        for x in range(940, 1050, 5):
            vals.append(f"X{x}:{row[x,0]},{row[x,1]},{row[x,2]}")
        print(f"Y={y}:")
        print("  " + " ".join(vals[:11]))
        print("  " + " ".join(vals[11:]))

if __name__ == "__main__":
    run()
