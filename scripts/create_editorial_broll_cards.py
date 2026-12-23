"""
scripts/create_editorial_broll_cards.py — Generate 4 compact, broadcast-grade editorial cards:
1. Fire Opal (Mexican Fire Opal crystal macro)
2. Tarot Life Store (Authentic Tarot card deck)
3. Date Night (Romantic restaurant dinner wine toast)
4. Chromatic Shift (Macro orange-to-green diffractive iridescence)

Employs 2x Supersampled Anti-Aliasing (SSAA) with cv2.INTER_AREA downsampling.
Card body: 380 x 420 px. Total canvas with shadow padding: 420 x 460 px.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Any

OUTPUT_DIR = Path("assets/graphics")

CARD_SPECS = [
    {
        "id": "broll_fire_opal_v3",
        "file_name": "broll_fire_opal_v3.png",
        "raw_img": "assets/graphics/fire_opal_wiki.jpg",
        "crop_box": (0.10, 0.55, 0.12, 0.85),  # (y1_pct, y2_pct, x1_pct, x2_pct)
        "pill_text": "NATURAL GEMSTONE",
        "title": "MEXICAN FIRE OPAL",
        "subtitle": "Venus Passion Stone • Mexico",
        "text_align": "left",
        "accent_bgr": (140, 195, 235),  # Champagne gold
    },
    {
        "id": "broll_tarot_store_v3",
        "file_name": "broll_tarot_store_v3.png",
        "raw_img": "assets/graphics/real_tarot_deck.jpg",
        "crop_box": (0.15, 0.90, 0.20, 0.85),
        "pill_text": "CURATED STORE",
        "title": "TAROT LIFE STORE",
        "subtitle": "Artisan Decks & Crystals",
        "text_align": "right",  # Align text away from speaker when card is on viewer-right
        "accent_bgr": (180, 160, 220),  # Soft lavender gold
    },
    {
        "id": "broll_date_night_v3",
        "file_name": "broll_date_night_v3.png",
        "raw_img": "assets/graphics/real_date_night.jpg",
        "crop_box": (0.25, 0.75, 0.15, 0.85),
        "pill_text": "LIFESTYLE",
        "title": "DATE NIGHT",
        "subtitle": "Friday Evening • Wine & Dine",
        "text_align": "left",
        "accent_bgr": (130, 180, 240),  # Warm amber
    },
    {
        "id": "broll_chromatic_shift_v3",
        "file_name": "broll_chromatic_shift_v3.png",
        "raw_img": "assets/graphics/chromatic_shift_macro.jpg",
        "crop_box": (0.0, 1.0, 0.0, 1.0),
        "pill_text": "OPTICAL PHENOMENON",
        "title": "ORANGE TO GREEN",
        "subtitle": "Diffractive Play-of-Color",
        "text_align": "right",  # Align text away from speaker when card is on viewer-right
        "accent_bgr": (110, 210, 140),  # Emerald prismatic green
    },
]


def draw_rounded_rect(img, x1, y1, x2, y2, r, color):
    cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
    cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
    cv2.circle(img, (x1 + r, y1 + r), r, color, -1, cv2.LINE_AA)
    cv2.circle(img, (x2 - r, y1 + r), r, color, -1, cv2.LINE_AA)
    cv2.circle(img, (x1 + r, y2 - r), r, color, -1, cv2.LINE_AA)
    cv2.circle(img, (x2 - r, y2 - r), r, color, -1, cv2.LINE_AA)


def generate_card(spec: Dict[str, Any]) -> Path:
    raw_path = Path(spec["raw_img"])
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing raw image: {raw_path}")

    img_raw = cv2.imread(str(raw_path))
    h_raw, w_raw, _ = img_raw.shape

    y1_p, y2_p, x1_p, x2_p = spec["crop_box"]
    cy1, cy2 = int(y1_p * h_raw), int(y2_p * h_raw)
    cx1, cx2 = int(x1_p * w_raw), int(x2_p * w_raw)
    cropped = img_raw[cy1:cy2, cx1:cx2]

    # Target dimensions: 380 x 420 card with 20px shadow pad
    target_card_w = 380
    target_card_h = 420
    target_pad = 20

    scale = 2
    card_w = target_card_w * scale
    card_h = target_card_h * scale
    pad = target_pad * scale
    canvas_w = card_w + pad * 2
    canvas_h = card_h + pad * 2
    canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)

    # 1. Soft drop shadow (alpha blur)
    shadow_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(shadow_mask, pad + 4, pad + 12, pad + card_w + 4, pad + card_h + 12, 44, 130)
    shadow_blur = cv2.GaussianBlur(shadow_mask, (51, 51), 18)
    canvas[:, :, 3] = shadow_blur

    # 2. Main card body
    card_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(card_mask, pad, pad, pad + card_w, pad + card_h, 36, 255)

    # Luxury dark obsidian slate body (BGR: 28, 22, 18, alpha 248)
    for c, val in enumerate([30, 24, 20]):
        canvas[:, :, c] = np.where(card_mask > 0, val, canvas[:, :, c])
    canvas[:, :, 3] = np.where(card_mask > 0, 248, canvas[:, :, 3])

    # 3. Fine perimeter border: 2px @ 2x scale
    inner_card_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(inner_card_mask, pad + 2, pad + 2, pad + card_w - 2, pad + card_h - 2, 34, 255)
    border_mask = cv2.subtract(card_mask, inner_card_mask)
    for c, val in enumerate(spec["accent_bgr"]):
        canvas[:, :, c] = np.where(border_mask > 0, val, canvas[:, :, c])
    canvas[:, :, 3] = np.where(border_mask > 0, 180, canvas[:, :, 3])

    # 4. Inset Image: width = card_w - 64, height = 480 @ 2x (240px final)
    ix1, iy1 = pad + 32, pad + 32
    img_w, img_h = card_w - 64, 480
    ix2, iy2 = ix1 + img_w, iy1 + img_h
    resized_photo = cv2.resize(cropped, (img_w, img_h), interpolation=cv2.INTER_AREA)

    sub_mask = np.zeros((img_h, img_w), dtype=np.uint8)
    draw_rounded_rect(sub_mask, 0, 0, img_w, img_h, 24, 255)

    for c in range(3):
        canvas[iy1:iy2, ix1:ix2, c] = np.where(sub_mask > 0, resized_photo[:, :, c], canvas[iy1:iy2, ix1:ix2, c])
    canvas[iy1:iy2, ix1:ix2, 3] = np.where(sub_mask > 0, 255, canvas[iy1:iy2, ix1:ix2, 3])

    # 5. Pill badge & text
    # Left-align or right-align text based on card placement
    align = spec["text_align"]
    pill_w = 300
    pill_h = 44
    if align == "left":
        px1 = pad + 32
    else:
        px1 = pad + card_w - 32 - pill_w
    py1 = pad + 544
    px2, py2 = px1 + pill_w, py1 + pill_h

    pill_mask = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    draw_rounded_rect(pill_mask, px1, py1, px2, py2, 22, 255)
    for c, val in enumerate([50, 38, 32]):
        canvas[:, :, c] = np.where(pill_mask > 0, val, canvas[:, :, c])
    
    cv2.putText(
        canvas,
        spec["pill_text"],
        (px1 + 24, py1 + 30),
        cv2.FONT_HERSHEY_DUPLEX,
        0.75,
        spec["accent_bgr"] + (255,),
        1,
        cv2.LINE_AA
    )

    # 6. Main Title
    if align == "left":
        tx = pad + 32
    else:
        # Measure text width to align cleanly on right
        (tw, _), _ = cv2.getTextSize(spec["title"], cv2.FONT_HERSHEY_DUPLEX, 1.45, 2)
        tx = pad + card_w - 32 - tw
    ty = pad + 656
    cv2.putText(canvas, spec["title"], (tx, ty), cv2.FONT_HERSHEY_DUPLEX, 1.45, (248, 248, 248, 255), 2, cv2.LINE_AA)

    # 7. Subtitle / Metadata
    if align == "left":
        sx = pad + 32
    else:
        (sw, _), _ = cv2.getTextSize(spec["subtitle"], cv2.FONT_HERSHEY_DUPLEX, 0.95, 1)
        sx = pad + card_w - 32 - sw
    sy = pad + 724
    cv2.putText(canvas, spec["subtitle"], (sx, sy), cv2.FONT_HERSHEY_DUPLEX, 0.95, (215, 215, 215, 255), 1, cv2.LINE_AA)

    # Downsample by 2x using INTER_AREA for supersampled anti-aliased edges
    final_canvas_w = canvas_w // 2
    final_canvas_h = canvas_h // 2
    final_card = cv2.resize(canvas, (final_canvas_w, final_canvas_h), interpolation=cv2.INTER_AREA)

    out_file = OUTPUT_DIR / spec["file_name"]
    cv2.imwrite(str(out_file), final_card)
    print(f"Created card '{spec['id']}': {out_file} ({final_canvas_w}x{final_canvas_h})")
    return out_file


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for spec in CARD_SPECS:
        generate_card(spec)

if __name__ == "__main__":
    main()
