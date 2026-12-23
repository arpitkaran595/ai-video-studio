"""
tests/test_broll_engine.py — Unit tests for procedural B-roll generation and overlay synthesis
"""

import json
from pathlib import Path
import tempfile
import unittest
import cv2

from core.timeline.broll_engine import (
    generate_procedural_broll_assets,
    build_narrative_broll_overlays,
)
from core.timeline.models import (
    EditPlan,
    OverlayPlan,
    OverlayPosition,
    OverlayTransition,
)


class TestBrollEngine(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.graphics_dir = Path(self.temp_dir.name) / "graphics"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_generate_procedural_broll_assets(self):
        paths = generate_procedural_broll_assets(self.graphics_dir)

        # 4 required visual assets
        self.assertIn("fire_opal", paths)
        self.assertIn("tarot_store", paths)
        self.assertIn("date_night", paths)
        self.assertIn("chromatic_shift", paths)

        for key, p in paths.items():
            self.assertTrue(p.exists(), f"Asset {key} does not exist at {p}")
            img = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
            self.assertIsNotNone(img, f"Failed to read image {p}")
            # Ensure 540x540 and 4 channels (RGBA)
            self.assertEqual(img.shape, (540, 540, 4), f"Asset {key} dimensions are not 540x540x4")

        # Verify manifest
        manifest_path = self.graphics_dir / "broll_manifest.json"
        self.assertTrue(manifest_path.exists())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["manifest_version"], "1.0.0")
        self.assertIn("CC0", manifest["license"])
        self.assertEqual(len(manifest["assets"]), 4)

    def test_build_narrative_broll_overlays(self):
        overlays = build_narrative_broll_overlays(self.graphics_dir, timeline_captions=[])

        self.assertEqual(len(overlays), 4)

        expected_ids = [
            "overlay_01_fire_opal",
            "overlay_02_tarot_store",
            "overlay_03_date_night",
            "overlay_04_chromatic_shift",
        ]
        actual_ids = [o.id for o in overlays]
        self.assertEqual(actual_ids, expected_ids)

        # Check timings
        self.assertEqual(overlays[0].timeline_start, 15.00)
        self.assertEqual(overlays[0].duration, 2.50)
        self.assertEqual(overlays[0].timeline_end, 17.50)

        self.assertEqual(overlays[1].timeline_start, 20.50)
        self.assertEqual(overlays[1].duration, 2.40)
        self.assertEqual(overlays[1].timeline_end, 22.90)

        self.assertEqual(overlays[2].timeline_start, 30.80)
        self.assertEqual(overlays[2].duration, 2.40)
        self.assertEqual(overlays[2].timeline_end, 33.20)

        self.assertEqual(overlays[3].timeline_start, 36.80)
        self.assertEqual(overlays[3].duration, 2.60)
        self.assertEqual(overlays[3].timeline_end, 39.40)

        # Check common properties
        for ov in overlays:
            self.assertEqual(ov.layer, 2)
            self.assertEqual(ov.position.x, "(W-w)/2")
            self.assertEqual(ov.position.y, "220")
            self.assertEqual(ov.transition.type, "fade")
            self.assertEqual(ov.transition.duration_seconds, 0.30)
            self.assertTrue(ov.source_path.exists())
            self.assertIn("CC0", ov.license)
            self.assertIn("AI Video Studio", ov.attribution)

    def test_overlay_serialization_with_edit_plan(self):
        overlays = build_narrative_broll_overlays(self.graphics_dir, timeline_captions=[])
        plan = EditPlan(
            plan_id="test_plan_overlays",
            title="Overlay Test Plan",
            overlays=overlays,
        )

        plan_json = plan.model_dump_json()
        loaded = EditPlan.model_validate_json(plan_json)

        self.assertEqual(len(loaded.overlays), 4)
        self.assertEqual(loaded.overlays[0].id, "overlay_01_fire_opal")
        self.assertEqual(loaded.overlays[0].timeline_end, 17.50)


if __name__ == "__main__":
    unittest.main()
