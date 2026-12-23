"""
scripts/inspect_assets_for_poc.py
"""
import cv2
import numpy as np

def inspect():
    img = cv2.imread('assets/graphics/broll_fire_opal.png', cv2.IMREAD_UNCHANGED)
    print("Shape:", img.shape)
    if len(img.shape) == 3 and img.shape[2] == 4:
        print("Alpha channel min:", img[:, :, 3].min(), "max:", img[:, :, 3].max())
    else:
        print("No alpha channel or not 4-channel")

if __name__ == "__main__":
    inspect()
