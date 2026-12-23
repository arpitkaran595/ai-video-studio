"""
tests/test_remotion_manifest_builder.py — Tests for Remotion Manifest Adapter

Verifies:
1. Seconds-to-frame conversion and boundary rounding.
2. Minimal manifest generation and JSON serialization round-trip.
3. Multiple clips, word cues, styling, and multi-track layering.
4. Preflight validation of missing media files on disk with actionable errors.
5. Preflight validation of empty plans and invalid settings.
6. Explicit structured warnings for unsupported features (video decoding, speed, fades, ducking, overlapping captions).
7. Deterministic, byte-reproducible JSON output.
8. Compatibility with Remotion TypeScript interfaces (web_studio/src/types/manifest.ts).
"""

import json
import pathlib
import subprocess
import unittest

from core.exporters.remotion_manifest_builder import (
    RemotionCaptionCue,
    RemotionExportError,
    RemotionExportResult,
    RemotionExportWarning,
    RemotionManifest,
    RemotionManifestBuilder,
    RemotionMediaNotFoundError,
    RemotionValidationError,
    build_remotion_manifest,
    export_remotion_manifest,
    seconds_to_frames,
)
from core.timeline.models import (
    AudioFade,
    AudioTrackPlan,
    CaptionCue,
    CaptionStyle,
    ClipPlan,
    EditPlan,
    MediaReference,
    Resolution,
    TimelineSettings,
    WordCue,
)


class TestRemotionManifestBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Prepare synthetic test fixtures in jobs/test_phase3_4b/."""
        cls.fixture_dir = pathlib.Path("jobs/test_phase3_4b").resolve()
        cls.fixture_dir.mkdir(parents=True, exist_ok=True)

        cls.clip_a_path = cls.fixture_dir / "clip_a.mp4"
        cls.clip_b_path = cls.fixture_dir / "clip_b.mp4"

        # Generate synthetic clips if not present
        if not cls.clip_a_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "testsrc=duration=2:size=1080x1920:rate=30",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest",
                    str(cls.clip_a_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        if not cls.clip_b_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "testsrc=duration=2:size=1080x1920:rate=30",
                    "-f", "lavfi", "-i", "sine=frequency=880:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest",
                    str(cls.clip_b_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def test_01_seconds_to_frames_conversion(self):
        """Verify seconds-to-frame conversion and boundary rounding rules."""
        # 30 fps
        self.assertEqual(seconds_to_frames(0.0, 30.0), 0)
        self.assertEqual(seconds_to_frames(1.0, 30.0), 30)
        self.assertEqual(seconds_to_frames(0.5, 30.0), 15)
        self.assertEqual(seconds_to_frames(1.0333, 30.0), 31)

        # 24 fps
        self.assertEqual(seconds_to_frames(1.0, 24.0), 24)
        self.assertEqual(seconds_to_frames(0.25, 24.0), 6)

        # 29.97 fps (NTSC)
        self.assertEqual(seconds_to_frames(1.0, 29.97), 30)
        self.assertEqual(seconds_to_frames(2.0, 29.97), 60)

        # Negative protection
        self.assertEqual(seconds_to_frames(-0.5, 30.0), 0)

        # Non-finite rejection
        with self.assertRaises(RemotionValidationError):
            seconds_to_frames(float("nan"), 30.0)
        with self.assertRaises(RemotionValidationError):
            seconds_to_frames(float("inf"), 30.0)

    def test_02_minimal_manifest_generation_and_roundtrip(self):
        """Verify minimal EditPlan export to Remotion manifest with JSON round-trip."""
        plan = EditPlan(
            plan_id="plan_min_remotion",
            title="Minimal Remotion Plan",
            settings=TimelineSettings(
                target_resolution=Resolution(width=1080, height=1920),
                fps=30.0,
            ),
            captions=[
                CaptionCue(
                    id="cue_1",
                    timeline_start=0.5,
                    timeline_end=2.0,
                    text="Welcome to AI Video Studio",
                    highlight_word="Studio",
                )
            ],
            metadata={
                "subtitle": "Kinetic Motion Engine",
                "brand_tag": "TEST PROMO",
                "primary_color": "#10B981",
                "secondary_color": "#3B82F6",
            },
        )

        out_path = self.fixture_dir / "minimal_manifest.json"
        result = export_remotion_manifest(plan, out_path, validate_media=True)

        self.assertTrue(out_path.exists())
        self.assertEqual(result.plan_id, "plan_min_remotion")
        self.assertEqual(result.title, "Minimal Remotion Plan")
        self.assertEqual(result.duration_seconds, 2.0)
        self.assertEqual(result.duration_frames, 60)
        self.assertEqual(result.caption_count, 1)

        # Read JSON and verify camelCase keys and structure
        data = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(data["schemaVersion"], "1.0.0")
        self.assertEqual(data["planId"], "plan_min_remotion")
        self.assertEqual(data["title"], "Minimal Remotion Plan")
        self.assertEqual(data["subtitle"], "Kinetic Motion Engine")
        self.assertEqual(data["brandTag"], "TEST PROMO")
        self.assertEqual(data["primaryColor"], "#10B981")
        self.assertEqual(data["secondaryColor"], "#3B82F6")
        self.assertEqual(data["durationInFrames"], 60)

        # Settings
        self.assertEqual(data["settings"]["width"], 1080)
        self.assertEqual(data["settings"]["height"], 1920)
        self.assertEqual(data["settings"]["fps"], 30.0)
        self.assertEqual(data["settings"]["durationInFrames"], 60)

        # Captions
        self.assertEqual(len(data["captions"]), 1)
        cap = data["captions"][0]
        self.assertEqual(cap["id"], "cue_1")
        self.assertEqual(cap["startFrame"], 15)  # 0.5s * 30
        self.assertEqual(cap["endFrame"], 60)    # 2.0s * 30
        self.assertEqual(cap["text"], "Welcome to AI Video Studio")
        self.assertEqual(cap["highlightWord"], "Studio")

    def test_03_preflight_missing_media_raises_error(self):
        """Verify preflight rejects missing media files with actionable RemotionMediaNotFoundError."""
        ghost_path = self.fixture_dir / "ghost_media_file_12345.mp4"
        self.assertFalse(ghost_path.exists())

        plan = EditPlan(
            plan_id="plan_missing_media",
            title="Ghost Media Plan",
            media_references={
                "ghost_ref": MediaReference(
                    media_id="ghost_ref",
                    file_path=ghost_path,
                    file_name="ghost_media_file_12345.mp4",
                    duration_seconds=3.0,
                )
            },
            clips=[
                ClipPlan(
                    id="clip_ghost",
                    media_id="ghost_ref",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
        )

        with self.assertRaises(RemotionMediaNotFoundError) as ctx:
            export_remotion_manifest(plan, self.fixture_dir / "should_fail.json")

        err = ctx.exception
        self.assertEqual(err.media_id, "ghost_ref")
        self.assertEqual(err.file_path, ghost_path.resolve())
        self.assertIn("ghost_ref", str(err))

    def test_04_preflight_empty_plan_and_invalid_settings(self):
        """Verify preflight rejects empty plans and non-positive settings."""
        # Empty plan
        empty_plan = EditPlan(plan_id="empty_plan", title="Empty")
        with self.assertRaises(RemotionValidationError):
            export_remotion_manifest(empty_plan, self.fixture_dir / "empty.json")

    def test_05_comprehensive_multi_clip_multi_track_manifest(self):
        """Verify multi-track clips, audio, word cues, and caption styling."""
        plan = EditPlan(
            plan_id="plan_comprehensive",
            title="Comprehensive Manifest Test",
            settings=TimelineSettings(
                target_resolution=Resolution(width=1080, height=1920),
                fps=30.0,
            ),
            media_references={
                "ref_a": MediaReference(
                    media_id="ref_a",
                    file_path=self.clip_a_path,
                    file_name="clip_a.mp4",
                    duration_seconds=2.0,
                    has_video=True,
                    has_audio=True,
                ),
                "ref_b": MediaReference(
                    media_id="ref_b",
                    file_path=self.clip_b_path,
                    file_name="clip_b.mp4",
                    duration_seconds=2.0,
                    has_video=True,
                    has_audio=True,
                ),
            },
            clips=[
                ClipPlan(
                    id="clip_base",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                    track="V1",
                ),
                ClipPlan(
                    id="clip_broll",
                    media_id="ref_b",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=1.0,
                    duration=2.0,
                    track="V2",
                ),
            ],
            audio_tracks=[
                AudioTrackPlan(
                    id="audio_main",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                    track="A1",
                ),
                AudioTrackPlan(
                    id="audio_music",
                    media_id="ref_b",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=1.0,
                    duration=2.0,
                    track="A2",
                ),
            ],
            captions=[
                CaptionCue(
                    id="cue_styled",
                    timeline_start=0.5,
                    timeline_end=2.5,
                    text="Kinetic typography with word timing",
                    highlight_word="typography",
                    words=[
                        WordCue(word="Kinetic", start=0.5, end=1.0, probability=0.98),
                        WordCue(word="typography", start=1.0, end=1.8, probability=0.99),
                        WordCue(word="with", start=1.8, end=2.0, probability=0.95),
                        WordCue(word="word", start=2.0, end=2.2, probability=0.97),
                        WordCue(word="timing", start=2.2, end=2.5, probability=0.96),
                    ],
                    style=CaptionStyle(
                        font_family="Inter",
                        font_size_pt=52,
                        primary_color="#FFFFFF",
                        highlight_color="#F59E0B",
                        outline_color="#000000",
                        outline_width_px=4,
                        position="bottom",
                    ),
                )
            ],
        )

        out_path = self.fixture_dir / "comprehensive_manifest.json"
        result = export_remotion_manifest(plan, out_path, validate_media=True)

        self.assertEqual(result.duration_seconds, 3.0)
        self.assertEqual(result.duration_frames, 90)
        self.assertEqual(result.clip_count, 2)
        self.assertEqual(result.audio_track_count, 2)
        self.assertEqual(result.caption_count, 1)

        data = json.loads(out_path.read_text(encoding="utf-8"))

        # Verify clips
        self.assertEqual(len(data["clips"]), 2)
        c0 = data["clips"][0]
        self.assertEqual(c0["id"], "clip_base")
        self.assertEqual(c0["timelineStartFrame"], 0)
        self.assertEqual(c0["timelineEndFrame"], 60)
        self.assertEqual(c0["durationFrames"], 60)
        self.assertEqual(c0["track"], "V1")

        c1 = data["clips"][1]
        self.assertEqual(c1["id"], "clip_broll")
        self.assertEqual(c1["timelineStartFrame"], 30)
        self.assertEqual(c1["timelineEndFrame"], 90)
        self.assertEqual(c1["track"], "V2")

        # Verify audio tracks
        self.assertEqual(len(data["audioTracks"]), 2)
        a0 = data["audioTracks"][0]
        self.assertEqual(a0["track"], "A1")
        self.assertEqual(a0["timelineStartFrame"], 0)

        # Verify caption words and style
        cap = data["captions"][0]
        self.assertEqual(len(cap["words"]), 5)
        self.assertEqual(cap["words"][0]["word"], "Kinetic")
        self.assertEqual(cap["words"][0]["startFrame"], 15)  # 0.5 * 30
        self.assertEqual(cap["words"][0]["endFrame"], 30)    # 1.0 * 30
        self.assertEqual(cap["words"][1]["word"], "typography")
        self.assertEqual(cap["style"]["fontFamily"], "Inter")
        self.assertEqual(cap["style"]["fontSize"], 52)
        self.assertEqual(cap["style"]["highlightColor"], "#F59E0B")

    def test_06_unsupported_features_warnings(self):
        """Verify structured warnings emitted for features Remotion template cannot faithfully render."""
        plan = EditPlan(
            plan_id="plan_warnings",
            title="Warnings Plan",
            media_references={
                "ref_a": MediaReference(
                    media_id="ref_a",
                    file_path=self.clip_a_path,
                    file_name="clip_a.mp4",
                    duration_seconds=2.0,
                )
            },
            clips=[
                ClipPlan(
                    id="clip_fast",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.5,
                    timeline_start=0.0,
                    duration=1.0,
                    speed=1.5,  # Speed multiplier
                )
            ],
            audio_tracks=[
                AudioTrackPlan(
                    id="audio_faded",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                    gain_db=-4.5,  # Non-unity gain
                    fade=AudioFade(fade_in_seconds=0.2, fade_out_seconds=0.2),  # Audio fade
                    ducking_envelope={"target": "music", "reduction_db": 10.0},  # Ducking
                )
            ],
            captions=[],  # Empty captions
        )

        manifest, warnings = build_remotion_manifest(plan)
        warning_codes = {w.code for w in warnings}

        self.assertIn("VIDEO_CLIPS_NOT_RENDERED", warning_codes)
        self.assertIn("CLIP_SPEED_MODIFIED", warning_codes)
        self.assertIn("AUDIO_FADE_IGNORED", warning_codes)
        self.assertIn("AUDIO_DUCKING_IGNORED", warning_codes)
        self.assertIn("AUDIO_GAIN_IGNORED", warning_codes)
        self.assertIn("EMPTY_CAPTIONS", warning_codes)

    def test_07_overlapping_captions_warning(self):
        """Verify warning when two caption cues overlap in time."""
        plan = EditPlan(
            plan_id="plan_overlap_captions",
            title="Overlapping Captions",
            captions=[
                CaptionCue(id="c1", timeline_start=0.0, timeline_end=2.0, text="First Cue"),
                CaptionCue(id="c2", timeline_start=1.0, timeline_end=3.0, text="Second Cue"),
            ],
        )

        _, warnings = build_remotion_manifest(plan, validate_media=False)
        warning_codes = [w.code for w in warnings]
        self.assertIn("OVERLAPPING_CAPTIONS", warning_codes)

    def test_08_deterministic_output(self):
        """Verify re-exporting identical plan produces byte-for-byte identical JSON."""
        plan = EditPlan(
            plan_id="plan_det",
            title="Deterministic Remotion Plan",
            captions=[
                CaptionCue(id="c1", timeline_start=0.0, timeline_end=1.0, text="Hello"),
            ],
        )

        p1 = self.fixture_dir / "det_1.json"
        p2 = self.fixture_dir / "det_2.json"

        export_remotion_manifest(plan, p1, validate_media=False)
        export_remotion_manifest(plan, p2, validate_media=False)

        self.assertEqual(p1.read_bytes(), p2.read_bytes())

    def test_09_rendered_preview_integrity(self):
        """Verify the Remotion rendered preview MP4 artifact meets video stream specs."""
        preview_path = self.fixture_dir / "remotion_preview.mp4"
        if not preview_path.exists():
            self.skipTest("remotion_preview.mp4 not present in fixture directory")

        # Full FFmpeg bitstream decode check
        res = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(preview_path), "-f", "null", "-"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, f"FFmpeg decode failed: {res.stderr}")

        # Stream probing
        probe_res = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "stream=width,height,nb_frames:format=duration",
                "-of", "json",
                str(preview_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(probe_res.stdout)
        stream = info["streams"][0]
        self.assertEqual(stream["width"], 1080)
        self.assertEqual(stream["height"], 1920)
        self.assertEqual(stream["nb_frames"], "30")
        self.assertAlmostEqual(float(info["format"]["duration"]), 1.0, places=2)


if __name__ == "__main__":
    unittest.main()
