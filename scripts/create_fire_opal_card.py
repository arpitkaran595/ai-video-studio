"""
scripts/create_fire_opal_card.py — Generate high-resolution broadcast editorial card for Fire Opal.
Uses authentic high-resolution photograph from Wikimedia Commons (CC BY-SA 4.0 / Dpulitzer).
Employs 2x Supersampled Anti-Aliasing (SSAA) for razor-sharp, print-grade typography and curves.
"""

import cv2
import numpy as np
from pathlib import Path

def generate_fire_opal_card() -> Path:
    raw_path = Path("assets/graphics/fire_opal_wiki.jpg")
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing raw image: {raw_path}")
    
    img_raw = cv2.imread(str(raw_path))
    h_raw, w_raw, _ = img_raw.shape

    # Focus crop on the vibrant opal crystal
    crop_y1, crop_y2 = int(0.10 * h_raw), int(0.55 * h_raw)
    crop_x1, crop_x2 = int(0.12 * w_raw), int(0.85 * w_raw)
    opal_crop = img_raw[crop_y1:crop_y2, crop_x1:crop_x2]

    # Target final dimensions
    target_card_w = 460
    target_card_h = 560
    target_pad = 24

    # 2x supersampling factor
    scale = 2
    card_w = target_card_w * scale
    card_h = target_card_h * scale
    pad = target_pad * scale
    canvas_w = card_w + pad * 2
    canvas_h = card_h + pad * 2
    canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)

    def draw_rounded_rect(img, x1, y1, x2, y2, r, color):
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        cv2.circle(img, (x1 + r, y1 + r), r, color, -1, cv2.LINE_AA)
        cv2.circle(img, (x2 - r, y1 + r), r, color, -1, cv2.LINE_AA)
        cv2.circle(img, (x1 + r, y2 - r), r, color, -1, cv2.LINE_AA)
        cv2.circle(img, (x2 - r, y2 - r), r, color, -1, cv2.LINE_AA)

    # 1. Soft drop shadow (alpha blur)
    shadow_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(shadow_mask, pad + 4, pad + 16, pad + card_w + 4, pad + card_h + 16, 56, 140)
    shadow_blur = cv2.GaussianBlur(shadow_mask, (63, 63), 24)
    canvas[:, :, 3] = shadow_blur

    # 2. Card body mask
    card_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(card_mask, pad, pad, pad + card_w, pad + card_h, 48, 255)

    # Fill card interior with dark luxury obsidian slate (BGR: 30, 24, 20)
    for c, val in enumerate([32, 25, 20]):
        canvas[:, :, c] = np.where(card_mask > 0, val, canvas[:, :, c])
    canvas[:, :, 3] = np.where(card_mask > 0, 248, canvas[:, :, 3])

    # 3. Subtle champagne-gold perimeter border (2px @ 2x)
    inner_card_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(inner_card_mask, pad + 2, pad + 2, pad + card_w - 2, pad + card_h - 2, 46, 255)
    border_mask = cv2.subtract(card_mask, inner_card_mask)
    for c, val in enumerate([140, 185, 225]):
        canvas[:, :, c] = np.where(border_mask > 0, val, canvas[:, :, c])
    canvas[:, :, 3] = np.where(border_mask > 0, 190, canvas[:, :, 3])

    # 4. Inset Image: 832 x 560 placed at (pad + 44, pad + 44)
    ix1, iy1 = pad + 44, pad + 44
    img_w, img_h = card_w - 88, 560
    ix2, iy2 = ix1 + img_w, iy1 + img_h
    opal_resized = cv2.resize(opal_crop, (img_w, img_h), interpolation=cv2.INTER_AREA)

    sub_mask = np.zeros((img_h, img_w), dtype=np.uint8)
    draw_rounded_rect(sub_mask, 0, 0, img_w, img_h, 32, 255)

    for c in range(3):
        canvas[iy1:iy2, ix1:ix2, c] = np.where(sub_mask > 0, opal_resized[:, :, c], canvas[iy1:iy2, ix1:ix2, c])
    canvas[iy1:iy2, ix1:ix2, 3] = np.where(sub_mask > 0, 255, canvas[iy1:iy2, ix1:ix2, 3])

    # 5. Pill badge: 'NATURAL SPECIMEN'
    px1, py1 = pad + 48, pad + 644
    px2, py2 = px1 + 360, py1 + 52
    pill_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(pill_mask, px1, py1, px2, py2, 26, 255)
    for c, val in enumerate([58, 44, 36]):
        canvas[:, :, c] = np.where(pill_mask > 0, val, canvas[:, :, c])
    cv2.putText(canvas, 'NATURAL SPECIMEN', (px1 + 32, py1 + 36), cv2.FONT_HERSHEY_DUPLEX, 0.88, (150, 205, 245, 255), 1, cv2.LINE_AA)

    # 6. Main Title: 'MEXICAN FIRE OPAL'
    cv2.putText(canvas, 'MEXICAN FIRE OPAL', (pad + 48, pad + 764), cv2.FONT_HERSHEY_DUPLEX, 1.76, (248, 248, 248, 255), 2, cv2.LINE_AA)

    # 7. Fine divider line
    cv2.line(canvas, (pad + 48, pad + 812), (pad + card_w - 48, pad + 812), (65, 55, 48, 255), 2, cv2.LINE_AA)

    # 8. Editorial metadata entries
    cv2.putText(canvas, 'OPTICAL PHENOMENON', (pad + 48, pad + 868), cv2.FONT_HERSHEY_DUPLEX, 0.84, (150, 150, 150, 255), 1, cv2.LINE_AA)
    cv2.putText(canvas, 'Diffractive Play-of-Color', (pad + 48, pad + 916), cv2.FONT_HERSHEY_DUPLEX, 1.16, (225, 225, 225, 255), 2, cv2.LINE_AA)

    cv2.putText(canvas, 'ORIGIN / LOCALITY', (pad + 48, pad + 988), cv2.FONT_HERSHEY_DUPLEX, 0.84, (150, 150, 150, 255), 1, cv2.LINE_AA)
    cv2.putText(canvas, 'Jalisco, Mexico', (pad + 48, pad + 1036), cv2.FONT_HERSHEY_DUPLEX, 1.16, (225, 225, 225, 255), 2, cv2.LINE_AA)

    # Downsample by 2x using INTER_AREA for perfect antialiased edges
    final_canvas_w = canvas_w // 2
    final_canvas_h = canvas_h // 2
    final_card = cv2.resize(canvas, (final_canvas_w, final_canvas_h), interpolation=cv2.INTER_AREA)

    out_path = Path("assets/graphics/fire_opal_editorial_card.png")
    cv2.imwrite(str(out_path), final_card)
    print(f"Created supersampled editorial card: {out_path} ({final_canvas_w}x{final_canvas_h})")
    return out_path

if __name__ == "__main__":
    generate_fire_opal_card()

