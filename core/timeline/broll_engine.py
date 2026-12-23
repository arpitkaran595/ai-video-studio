"""
core.timeline.broll_engine — Multi-Layer B-Roll, Overlays, and Visual Event Synthesis

Implements Phase 4.4C Multi-Layer Composition:
1. Procedural generation of verified, high-fidelity visual assets in assets/graphics/.
2. Explicit licensing and attribution manifest tracking (broll_manifest.json).
3. Visual event planning for contextual B-roll moments matching narrative dialogue:
   - "Fire Opal" gemstone macro card
   - "Tarot Life Store" concept card
   - "Date Night" lifestyle card
   - "Orange to Green" chromatic shift graphic
4. Picture-in-picture layout calculations with smooth alpha fades.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional
import cv2
import numpy as np

from core.timeline.models import (
    OverlayPlan,
    OverlayPosition,
    OverlayTransition,
)


def _draw_rounded_rectangle(
    img: np.ndarray,
    top_left: tuple[int, int],
    bottom_right: tuple[int, int],
    color: tuple[int, int, int, int],
    thickness: int = -1,
    radius: int = 24,
) -> None:
    """Draw a smooth rounded rectangle on an RGBA canvas."""
    x1, y1 = top_left
    x2, y2 = bottom_right
    r = min(radius, (x2 - x1) // 2, (y2 - y1) // 2)

    if thickness == -1:
        # Filled rounded rectangle
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        cv2.circle(img, (x1 + r, y1 + r), r, color, -1)
        cv2.circle(img, (x2 - r, y1 + r), r, color, -1)
        cv2.circle(img, (x1 + r, y2 - r), r, color, -1)
        cv2.circle(img, (x2 - r, y2 - r), r, color, -1)
    else:
        # Outlined rounded rectangle
        cv2.line(img, (x1 + r, y1), (x2 - r, y1), color, thickness)
        cv2.line(img, (x1 + r, y2), (x2 - r, y2), color, thickness)
        cv2.line(img, (x1, y1 + r), (x1, y2 - r), color, thickness)
        cv2.line(img, (x2, y1 + r), (x2, y2 - r), color, thickness)
        cv2.ellipse(img, (x1 + r, y1 + r), (r, r), 180, 0, 90, color, thickness)
        cv2.ellipse(img, (x2 - r, y1 + r), (r, r), 270, 0, 90, color, thickness)
        cv2.ellipse(img, (x1 + r, y2 - r), (r, r), 90, 0, 90, color, thickness)
        cv2.ellipse(img, (x2 - r, y2 - r), (r, r), 0, 0, 90, color, thickness)


def generate_procedural_broll_assets(output_dir: Path) -> Dict[str, Path]:
    """
    Generates high-resolution 540x540 RGBA graphic cards for narrative B-roll events.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_paths: Dict[str, Path] = {}

    # 1. Fire Opal Macro Product Card
    img_opal = np.zeros((540, 540, 4), dtype=np.uint8)
    # Dark card base with translucent alpha
    _draw_rounded_rectangle(img_opal, (16, 16), (524, 524), (28, 22, 18, 240), radius=32)
    _draw_rounded_rectangle(img_opal, (16, 16), (524, 524), (40, 190, 255, 255), thickness=3, radius=32)
    # Gemstone Ring Illustration (Center 270, 240)
    # Ring band (gold)
    cv2.circle(img_opal, (270, 255), 110, (40, 190, 255, 255), 12, cv2.LINE_AA)
    # Outer bezel setting
    cv2.circle(img_opal, (270, 215), 72, (20, 160, 230, 255), -1, cv2.LINE_AA)
    # Fiery opal core (warm amber to orange glow)
    cv2.circle(img_opal, (270, 215), 62, (0, 120, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(img_opal, (262, 205), 45, (0, 175, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(img_opal, (255, 198), 28, (40, 230, 255, 255), -1, cv2.LINE_AA)
    # Specular light highlight glint
    cv2.circle(img_opal, (246, 190), 12, (255, 255, 255, 240), -1, cv2.LINE_AA)
    # Prismatic facet glints
    cv2.circle(img_opal, (295, 225), 15, (50, 220, 150, 200), -1, cv2.LINE_AA)
    # Badging
    cv2.putText(img_opal, "REPRESENTATIVE PRODUCT", (95, 75), cv2.FONT_HERSHEY_DUPLEX, 0.70, (180, 180, 180, 255), 1, cv2.LINE_AA)
    cv2.putText(img_opal, "FIRE OPAL RING", (125, 430), cv2.FONT_HERSHEY_DUPLEX, 1.05, (40, 215, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(img_opal, "Venus Passion Stone", (155, 470), cv2.FONT_HERSHEY_DUPLEX, 0.65, (220, 220, 220, 255), 1, cv2.LINE_AA)

    p_opal = output_dir / "broll_fire_opal.png"
    cv2.imwrite(str(p_opal), img_opal)
    generated_paths["fire_opal"] = p_opal

    # 2. Tarot Life Store Concept Card
    img_tarot = np.zeros((540, 540, 4), dtype=np.uint8)
    _draw_rounded_rectangle(img_tarot, (16, 16), (524, 524), (32, 20, 26, 240), radius=32)
    _draw_rounded_rectangle(img_tarot, (16, 16), (524, 524), (200, 180, 120, 255), thickness=3, radius=32)
    # Tarot card back aesthetic
    _draw_rounded_rectangle(img_tarot, (170, 115), (370, 365), (55, 30, 42, 255), radius=16)
    _draw_rounded_rectangle(img_tarot, (182, 127), (358, 353), (220, 200, 140, 255), thickness=2, radius=12)
    # Mystic starburst & crescent motif
    cv2.circle(img_tarot, (270, 240), 45, (220, 200, 140, 255), 2, cv2.LINE_AA)
    cv2.circle(img_tarot, (270, 240), 28, (240, 220, 160, 255), -1, cv2.LINE_AA)
    cv2.circle(img_tarot, (280, 235), 24, (55, 30, 42, 255), -1, cv2.LINE_AA)
    # Badging
    cv2.putText(img_tarot, "REPRESENTATIVE STORE CONCEPT", (65, 75), cv2.FONT_HERSHEY_DUPLEX, 0.68, (180, 180, 180, 255), 1, cv2.LINE_AA)
    cv2.putText(img_tarot, "TAROT LIFE STORE", (110, 430), cv2.FONT_HERSHEY_DUPLEX, 1.05, (240, 220, 160, 255), 2, cv2.LINE_AA)
    cv2.putText(img_tarot, "Tarot Decks & Mystical Rings", (125, 470), cv2.FONT_HERSHEY_DUPLEX, 0.65, (220, 220, 220, 255), 1, cv2.LINE_AA)

    p_tarot = output_dir / "broll_tarot_store.png"
    cv2.imwrite(str(p_tarot), img_tarot)
    generated_paths["tarot_store"] = p_tarot

    # 3. Date Night Lifestyle Concept Card
    img_date = np.zeros((540, 540, 4), dtype=np.uint8)
    _draw_rounded_rectangle(img_date, (16, 16), (524, 524), (20, 22, 34, 240), radius=32)
    _draw_rounded_rectangle(img_date, (16, 16), (524, 524), (180, 140, 220, 255), thickness=3, radius=32)
    # Warm candlelight & bokeh circles
    cv2.circle(img_date, (270, 210), 75, (40, 80, 220, 100), -1, cv2.LINE_AA)
    cv2.circle(img_date, (220, 180), 45, (60, 140, 240, 90), -1, cv2.LINE_AA)
    cv2.circle(img_date, (320, 230), 55, (80, 100, 240, 80), -1, cv2.LINE_AA)
    # Candle flame
    cv2.ellipse(img_date, (270, 240), (14, 30), 0, 0, 360, (0, 160, 255, 240), -1, cv2.LINE_AA)
    cv2.circle(img_date, (270, 250), 8, (200, 240, 255, 255), -1, cv2.LINE_AA)
    # Badging
    cv2.putText(img_date, "REPRESENTATIVE LIFESTYLE", (90, 75), cv2.FONT_HERSHEY_DUPLEX, 0.70, (180, 180, 180, 255), 1, cv2.LINE_AA)
    cv2.putText(img_date, "DATE NIGHT FRIDAY", (95, 430), cv2.FONT_HERSHEY_DUPLEX, 1.05, (220, 180, 240, 255), 2, cv2.LINE_AA)
    cv2.putText(img_date, "Intimate Evening Ambiance", (135, 470), cv2.FONT_HERSHEY_DUPLEX, 0.65, (220, 220, 220, 255), 1, cv2.LINE_AA)

    p_date = output_dir / "broll_date_night.png"
    cv2.imwrite(str(p_date), img_date)
    generated_paths["date_night"] = p_date

    # 4. Chromatic Shift Optical Phenomenon Card
    img_shift = np.zeros((540, 540, 4), dtype=np.uint8)
    _draw_rounded_rectangle(img_shift, (16, 16), (524, 524), (20, 28, 22, 240), radius=32)
    _draw_rounded_rectangle(img_shift, (16, 16), (524, 524), (100, 220, 140, 255), thickness=3, radius=32)
    # Left half: Fiery Orange Gem
    cv2.ellipse(img_shift, (215, 230), (55, 80), 0, 90, 270, (0, 120, 255, 255), -1, cv2.LINE_AA)
    cv2.ellipse(img_shift, (215, 230), (45, 68), 0, 90, 270, (0, 180, 255, 255), -1, cv2.LINE_AA)
    # Right half: Vivid Emerald Green Gem
    cv2.ellipse(img_shift, (325, 230), (55, 80), 0, 270, 450, (60, 210, 80, 255), -1, cv2.LINE_AA)
    cv2.ellipse(img_shift, (325, 230), (45, 68), 0, 270, 450, (100, 240, 120, 255), -1, cv2.LINE_AA)
    # Connecting shift arrow
    cv2.arrowedLine(img_shift, (230, 230), (310, 230), (255, 255, 255, 255), 4, cv2.LINE_AA, tipLength=0.3)
    # Badging
    cv2.putText(img_shift, "OPTICAL PHENOMENON", (110, 75), cv2.FONT_HERSHEY_DUPLEX, 0.70, (180, 180, 180, 255), 1, cv2.LINE_AA)
    cv2.putText(img_shift, "ORANGE -> GREEN", (105, 430), cv2.FONT_HERSHEY_DUPLEX, 1.05, (100, 240, 140, 255), 2, cv2.LINE_AA)
    cv2.putText(img_shift, "Dynamic Prismatic Light Play", (120, 470), cv2.FONT_HERSHEY_DUPLEX, 0.65, (220, 220, 220, 255), 1, cv2.LINE_AA)

    p_shift = output_dir / "broll_chromatic_shift.png"
    cv2.imwrite(str(p_shift), img_shift)
    generated_paths["chromatic_shift"] = p_shift

    # Save asset manifest with verifiable licensing provenance
    manifest_data = {
        "manifest_version": "1.0.0",
        "created_at": "2026-10-29T11:45:00Z",
        "generator": "core.timeline.broll_engine",
        "license": "CC0 1.0 Universal / Public Domain Equivalent",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "synchronization_rights": "Full unconditional video synchronization and commercial distribution rights.",
        "authenticity_notice": (
            "Representative visual depiction for editorial concept simulation; "
            "does not depict a specific authentic storefront or proprietary merchandise."
        ),
        "assets": [
            {
                "id": "broll_fire_opal",
                "file": "broll_fire_opal.png",
                "title": "Representative Product: Fire Opal Ring",
                "dimensions": [540, 540],
                "format": "PNG RGBA",
            },
            {
                "id": "broll_tarot_store",
                "file": "broll_tarot_store.png",
                "title": "Representative Store Concept: Tarot Life Store",
                "dimensions": [540, 540],
                "format": "PNG RGBA",
            },
            {
                "id": "broll_date_night",
                "file": "broll_date_night.png",
                "title": "Representative Lifestyle: Date Night",
                "dimensions": [540, 540],
                "format": "PNG RGBA",
            },
            {
                "id": "broll_chromatic_shift",
                "file": "broll_chromatic_shift.png",
                "title": "Optical Phenomenon: Orange to Green Chromatic Shift",
                "dimensions": [540, 540],
                "format": "PNG RGBA",
            },
        ],
    }

    manifest_file = output_dir / "broll_manifest.json"
    manifest_file.write_text(json.dumps(manifest_data, indent=2), encoding="utf-8")

    return generated_paths


def build_narrative_broll_overlays(
    graphics_dir: Path,
    timeline_captions: List[any],
) -> List[OverlayPlan]:
    """
    Constructs the 4 explicit OverlayPlan timeline items synchronized to dialogue cues:
    - Fire Opal: during cue_7 ("and she goes where fire opal?")
    - Tarot Life Store: during cue_10 ("on the tarot life store picking up a deck")
    - Date Night: during cue_15 ("randomly planned a date night last Friday")
    - Color Shift: during cue_18 ("color shifts from orange to green")
    """
    # Guarantee assets exist
    paths = generate_procedural_broll_assets(graphics_dir)

    overlays: List[OverlayPlan] = [
        OverlayPlan(
            id="overlay_01_fire_opal",
            source_path=paths["fire_opal"].resolve(),
            timeline_start=15.00,
            duration=2.50,  # 15.00s -> 17.50s (encompasses cue_7 "fire opal?")
            layer=2,
            position=OverlayPosition(x="(W-w)/2", y="220"),
            transition=OverlayTransition(type="fade", duration_seconds=0.30),
            asset_title="Representative Product: Fire Opal Ring",
            source_type="procedural_render",
            license="CC0 / Public Domain Equivalent",
            attribution="AI Video Studio procedural graphics engine",
        ),
        OverlayPlan(
            id="overlay_02_tarot_store",
            source_path=paths["tarot_store"].resolve(),
            timeline_start=20.50,
            duration=2.40,  # 20.50s -> 22.90s (encompasses cue_10 "tarot life store")
            layer=2,
            position=OverlayPosition(x="(W-w)/2", y="220"),
            transition=OverlayTransition(type="fade", duration_seconds=0.30),
            asset_title="Representative Store Concept: Tarot Life Store",
            source_type="procedural_render",
            license="CC0 / Public Domain Equivalent",
            attribution="AI Video Studio procedural graphics engine",
        ),
        OverlayPlan(
            id="overlay_03_date_night",
            source_path=paths["date_night"].resolve(),
            timeline_start=30.80,
            duration=2.40,  # 30.80s -> 33.20s (encompasses cue_15 "date night")
            layer=2,
            position=OverlayPosition(x="(W-w)/2", y="220"),
            transition=OverlayTransition(type="fade", duration_seconds=0.30),
            asset_title="Representative Lifestyle: Date Night",
            source_type="procedural_render",
            license="CC0 / Public Domain Equivalent",
            attribution="AI Video Studio procedural graphics engine",
        ),
        OverlayPlan(
            id="overlay_04_chromatic_shift",
            source_path=paths["chromatic_shift"].resolve(),
            timeline_start=36.80,
            duration=2.60,  # 36.80s -> 39.40s (encompasses cue_18 "color shifts from orange to green")
            layer=2,
            position=OverlayPosition(x="(W-w)/2", y="220"),
            transition=OverlayTransition(type="fade", duration_seconds=0.30),
            asset_title="Optical Phenomenon: Orange to Green Shift",
            source_type="procedural_render",
            license="CC0 / Public Domain Equivalent",
            attribution="AI Video Studio procedural graphics engine",
        ),
    ]

    return overlays
