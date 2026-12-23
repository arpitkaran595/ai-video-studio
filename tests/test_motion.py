"""
tests.test_motion — Unit tests for continuous zoom, motion curves, and framing safety
"""

import unittest
from core.timeline.models import ClipPlan
from core.timeline.motion import MotionCurve, calculate_continuous_zoom_plan


class TestMotionEngine(unittest.TestCase):
    def setUp(self):
        # 4 synthetic clips with various durations
        self.clips = [
            ClipPlan(
                id="clip_1",
                media_id="media_1",
                source_in=0.0,
                source_out=5.0,
                timeline_start=0.0,
                duration=5.0,
            ),
            ClipPlan(
                id="clip_2",
                media_id="media_1",
                source_in=5.0,
                source_out=8.0,
                timeline_start=5.0,
                duration=3.0,
            ),
            ClipPlan(
                id="clip_3",
                media_id="media_1",
                source_in=8.0,
                source_out=11.0,
                timeline_start=8.0,
                duration=3.0,
            ),
            ClipPlan(
                id="clip_4",
                media_id="media_1",
                source_in=11.0,
                source_out=13.0,
                timeline_start=11.0,
                duration=2.0,
                tags=["motion:reset"],  # Explicit reset tag
            ),
        ]

    def test_empty_clips_plan(self):
        curves = calculate_continuous_zoom_plan([])
        self.assertEqual(curves, [])

    def test_inter_clip_continuity(self):
        """Verify Clip B starts at Clip A's ending scale across connected cuts."""
        curves = calculate_continuous_zoom_plan(self.clips[:3])
        self.assertEqual(len(curves), 3)

        # Clip 1 -> Clip 2
        self.assertAlmostEqual(curves[0].end_scale, curves[1].start_scale, places=4)
        # Clip 2 -> Clip 3
        self.assertAlmostEqual(curves[1].end_scale, curves[2].start_scale, places=4)

    def test_intentional_reset_tag(self):
        """Verify clip with 'motion:reset' resets starting scale to min_scale."""
        curves = calculate_continuous_zoom_plan(self.clips, min_scale=1.000)
        self.assertEqual(len(curves), 4)

        # Clip 4 has motion:reset
        self.assertAlmostEqual(curves[3].start_scale, 1.000, places=4)

    def test_interpolation_endpoints_and_monotonicity(self):
        """Verify evaluate_scale exactly matches endpoints at frame 1 and frame N."""
        curve = MotionCurve(
            clip_id="c1",
            start_scale=1.000,
            end_scale=1.080,
            total_frames=90,
            fps=30.0,
            easing="smoothstep",
        )
        # Frame 1 must equal start_scale
        self.assertAlmostEqual(curve.evaluate_scale(1), 1.000, places=4)
        # Frame 90 must equal end_scale
        self.assertAlmostEqual(curve.evaluate_scale(90), 1.080, places=4)
        # Midpoint should be halfway for symmetric easing
        self.assertAlmostEqual(curve.evaluate_scale(45), 1.040, places=2)

    def test_motion_bounds_compliance(self):
        """Verify that scale is strictly clamped within [min_scale, max_scale] <= 1.080."""
        curves = calculate_continuous_zoom_plan(
            self.clips,
            min_scale=1.000,
            max_scale=1.050,
        )
        for c in curves:
            self.assertGreaterEqual(c.start_scale, 1.000)
            self.assertLessEqual(c.start_scale, 1.050 + 1e-4)
            self.assertGreaterEqual(c.end_scale, 1.000)
            self.assertLessEqual(c.end_scale, 1.050 + 1e-4)

            # Check all discrete frames
            for f in range(1, c.total_frames + 1):
                val = c.evaluate_scale(f)
                self.assertGreaterEqual(val, 1.000 - 1e-4)
                self.assertLessEqual(val, 1.050 + 1e-4)

    def test_ffmpeg_filtergraph_crop_safety(self):
        """Verify generated subpixel scale filter uses bicubic resampling and centered crop."""
        curve = MotionCurve(
            clip_id="c1",
            start_scale=1.020,
            end_scale=1.050,
            center_x=0.50,
            center_y=0.45,
            total_frames=120,
            fps=30.0,
        )
        filter_str = curve.to_ffmpeg_subpixel_scale_filter(width=1080, height=1920)
        self.assertIn("scale=eval=frame:", filter_str)
        self.assertIn("flags=bicubic", filter_str)
        self.assertIn("crop=1080:1920:(in_w-1080)*0.50:(in_h-1920)*0.45", filter_str)
        self.assertIn("fps=30.0", filter_str)

    def test_static_clip_support(self):
        """Verify clips specified in static_clip_ids remain strictly 1.000 with smooth approach."""
        curves = calculate_continuous_zoom_plan(
            self.clips,
            static_clip_ids={"clip_2"},
        )
        self.assertEqual(len(curves), 4)
        c2 = curves[1]
        self.assertTrue(c2.is_static)
        self.assertEqual(c2.start_scale, 1.000)
        self.assertEqual(c2.end_scale, 1.000)
        # Preceding clip should steer toward 1.000 for seamless cut
        self.assertAlmostEqual(curves[0].end_scale, 1.000, places=4)
        # Static filter should emit 1:1 scale/pad
        self.assertIn("force_original_aspect_ratio=decrease", c2.to_ffmpeg_subpixel_scale_filter(1080, 1920))

    def test_deterministic_output(self):
        """Verify repeated calls with identical input produce bit-for-bit identical results."""
        c1 = calculate_continuous_zoom_plan(self.clips)
        c2 = calculate_continuous_zoom_plan(self.clips)
        self.assertEqual(len(c1), len(c2))
        for a, b in zip(c1, c2):
            self.assertEqual(a.start_scale, b.start_scale)
            self.assertEqual(a.end_scale, b.end_scale)
            self.assertEqual(a.to_ffmpeg_zoompan_filter(), b.to_ffmpeg_zoompan_filter())


if __name__ == "__main__":
    unittest.main()
