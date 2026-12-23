"""
Analyzes all 14 audit strips for text width, height, horizontal center, and contrast.
"""
from pathlib import Path
import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
audit_dir = PROJECT_ROOT / "jobs/rough-cut-test-02/phase_5_2_karaoke/audit_screenshots"

strips = sorted(audit_dir.glob("strip_*.jpg"))
print(f"Analyzing {len(strips)} strips...")

results = []

for strip_path in strips:
    img = cv2.imread(str(strip_path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Mask text: bright white (gray > 200) or yellow
    yellow = (img[:, :, 2] > 180) & (img[:, :, 1] > 160) & (img[:, :, 0] < 100)
    white = gray > 200
    text_mask = yellow | white

    ys, xs = np.where(text_mask)
    if len(xs) == 0:
        print(f"{strip_path.name}: NO TEXT")
        continue

    min_x, max_x = int(np.min(xs)), int(np.max(xs))
    min_y, max_y = int(np.min(ys)), int(np.max(ys))
    w = max_x - min_x
    h = max_y - min_y
    center_x = (min_x + max_x) / 2.0 + 100  # crop was at x=100

    # Ambient background luminance outside outline
    outline_mask = (img[:, :, 0] < 20) & (img[:, :, 1] < 20) & (img[:, :, 2] < 20)
    bg_mask = (~text_mask) & (~outline_mask)
    bg_lum = float(np.mean(gray[bg_mask])) if np.sum(bg_mask) > 0 else 0.0

    # Yellow pixel fraction
    yellow_frac = float(np.sum(yellow)) / float(np.sum(text_mask)) if np.sum(text_mask) > 0 else 0.0

    results.append({
        "name": strip_path.name,
        "width_px": w,
        "width_pct": round(w / 1080.0 * 100, 1),
        "height_px": h,
        "center_x": round(center_x, 1),
        "offset_from_screen_center": round(center_x - 540.0, 1),
        "yellow_pct": round(yellow_frac * 100, 1),
        "bg_luminance": round(bg_lum, 1),
    })

for r in results:
    print(f"{r['name']}: W={r['width_px']}px ({r['width_pct']}%), H={r['height_px']}px, CenterX={r['center_x']}px (offset: {r['offset_from_screen_center']:+.1f}px), Yellow: {r['yellow_pct']}%, BG Lum: {r['bg_luminance']}")
