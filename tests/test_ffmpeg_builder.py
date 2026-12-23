"""
tests/test_ffmpeg_builder.py — Tests for FFmpeg Filtergraph & MP4 Exporter

Verifies:
1. Deterministic render-plan construction (command arguments, filtergraph).
2. Existing-output protection (overwrite=False raises RenderOutputExistsError).
3. Preflight validation of missing media files (MissingMediaError).
4. Preflight validation of invalid source time ranges (InvalidTimeRangeError).
5. Unsupported features handling (strict=True raises UnsupportedFeatureError; strict=False emits FFmpegRenderWarning).
6. End-to-end rendering of a sequential two-clip vertical MP4.
7. Output stream verification via ffprobe (1080x1920, 30 fps, duration, h264/aac).
8. Full FFmpeg bitstream decode check (zero decode errors).
9. Video-only clip rendering without audio streams.
"""

import pathlib
import subprocess
import unittest

from core.analyzer.probing import probe_media
from core.exporters.ffmpeg_builder import (
    FFmpegBuilder,
    FFmpegExportError,
    FFmpegRenderPlan,
    FFmpegRenderResult,
    FFmpegRenderWarning,
    InvalidTimeRangeError,
    MissingMediaError,
    RenderExecutionError,
    RenderOutputExistsError,
    UnsupportedFeatureError,
    plan_ffmpeg_render,
    render_ffmpeg_mp4,
)
from core.timeline.models import (
    AudioFade,
    AudioTrackPlan,
    CaptionCue,
    ClipPlan,
    EditPlan,
    MediaReference,
    OverlayPlan,
    OverlayPosition,
    OverlayTransition,
    Resolution,
    TimelineSettings,
)


class TestFFmpegBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Prepare synthetic test fixtures in jobs/test_phase3_4c/."""
        cls.fixture_dir = pathlib.Path("jobs/test_phase3_4c").resolve()
        cls.fixture_dir.mkdir(parents=True, exist_ok=True)

        cls.clip_a_path = cls.fixture_dir / "clip_a.mp4"
        cls.clip_b_path = cls.fixture_dir / "clip_b.mp4"
        cls.clip_no_audio_path = cls.fixture_dir / "clip_no_audio.mp4"

        # Generate synthetic test clip A (portrait, with 440Hz audio)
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

        # Generate synthetic test clip B (portrait, with 880Hz audio)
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

        # Generate synthetic test clip without audio
        if not cls.clip_no_audio_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "testsrc=duration=2:size=1080x1920:rate=30",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(cls.clip_no_audio_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        # Generate synthetic test overlay PNG
        cls.overlay_png_path = cls.fixture_dir / "test_overlay.png"
        if not cls.overlay_png_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "color=c=red:s=100x100:d=1",
                    "-vframes", "1",
                    str(cls.overlay_png_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def test_01_deterministic_render_plan(self):
        """Verify render plan creates explicit command args and filtergraph deterministically."""
        plan = EditPlan(
            plan_id="plan_det",
            title="Deterministic Render Plan",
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
                    id="clip_1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                ),
                ClipPlan(
                    id="clip_2",
                    media_id="ref_b",
                    source_in=0.5,
                    source_out=1.5,
                    timeline_start=1.0,
                    duration=1.0,
                ),
            ],
        )

        out_path = self.fixture_dir / "det_out.mp4"
        rp1 = plan_ffmpeg_render(plan, out_path, overwrite=True)
        rp2 = plan_ffmpeg_render(plan, out_path, overwrite=True)

        self.assertEqual(rp1.command_args, rp2.command_args)
        self.assertEqual(rp1.filtergraph, rp2.filtergraph)
        self.assertEqual(rp1.duration_seconds, 2.0)
        self.assertEqual(rp1.target_width, 1080)
        self.assertEqual(rp1.target_height, 1920)
        self.assertEqual(rp1.target_fps, 30.0)
        self.assertTrue(rp1.has_audio)

    def test_02_existing_output_protection(self):
        """Verify RenderOutputExistsError is raised when file exists and overwrite=False."""
        existing_file = self.fixture_dir / "existing_dummy.mp4"
        existing_file.write_text("existing content", encoding="utf-8")

        plan = EditPlan(
            plan_id="plan_existing",
            title="Existing Protection",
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
                    id="clip_1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
        )

        # overwrite=False must raise RenderOutputExistsError
        with self.assertRaises(RenderOutputExistsError):
            plan_ffmpeg_render(plan, existing_file, overwrite=False)

        with self.assertRaises(RenderOutputExistsError):
            render_ffmpeg_mp4(plan, existing_file, overwrite=False)

    def test_03_preflight_missing_media_raises_error(self):
        """Verify MissingMediaError is raised when source media does not exist."""
        ghost_path = self.fixture_dir / "non_existent_clip_xyz.mp4"
        self.assertFalse(ghost_path.exists())

        plan = EditPlan(
            plan_id="plan_missing",
            title="Missing Media",
            media_references={
                "ghost": MediaReference(
                    media_id="ghost",
                    file_path=ghost_path,
                    file_name="non_existent_clip_xyz.mp4",
                    duration_seconds=2.0,
                )
            },
            clips=[
                ClipPlan(
                    id="c1",
                    media_id="ghost",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
        )

        with self.assertRaises(MissingMediaError) as ctx:
            plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True)

        self.assertEqual(ctx.exception.media_id, "ghost")
        self.assertEqual(ctx.exception.file_path, ghost_path.resolve())

    def test_04_preflight_invalid_source_range(self):
        """Verify InvalidTimeRangeError is raised when clip boundaries exceed media duration."""
        # Media duration is 2.0s, but source_out is 5.0s
        plan = EditPlan(
            plan_id="plan_invalid_range",
            title="Invalid Range",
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
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=5.0,  # Exceeds 2.0s duration
                    timeline_start=0.0,
                    duration=5.0,
                )
            ],
        )

        with self.assertRaises(InvalidTimeRangeError):
            plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True)

    def test_05_unsupported_features_policy(self):
        """Verify strict=True raises UnsupportedFeatureError and strict=False emits warnings."""
        plan = EditPlan(
            plan_id="plan_unsupported",
            title="Unsupported Features",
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
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.5,
                    timeline_start=0.0,
                    duration=1.0,
                    speed=1.5,  # Speed multiplier
                )
            ],
            captions=[
                CaptionCue(
                    id="cap1",
                    timeline_start=0.0,
                    timeline_end=1.0,
                    text="Hello World",
                )
            ],
            audio_tracks=[
                AudioTrackPlan(
                    id="a1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                    fade=AudioFade(fade_in_seconds=0.2, fade_out_seconds=0.2),
                    ducking_envelope={"target": "music", "reduction_db": 10},
                )
            ],
        )

        # strict=True must raise UnsupportedFeatureError
        with self.assertRaises(UnsupportedFeatureError):
            plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True, strict=True)

        # strict=False collects warnings without raising
        render_plan = plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True, strict=False)
        warning_codes = {w.code for w in render_plan.warnings}
        self.assertIn("CLIP_SPEED_UNSUPPORTED", warning_codes)
        self.assertIn("CAPTIONS_BURNING_UNSUPPORTED", warning_codes)
        self.assertIn("AUDIO_FADE_UNSUPPORTED", warning_codes)
        self.assertIn("AUDIO_DUCKING_UNSUPPORTED", warning_codes)

    def test_06_render_sequential_two_clip_mp4(self):
        """End-to-end render test: sequential two-clip vertical MP4 assembly."""
        plan = EditPlan(
            plan_id="plan_two_clip_render",
            title="Two Clip Render",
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
                    id="clip_part_1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.5,
                    timeline_start=0.0,
                    duration=1.5,
                ),
                ClipPlan(
                    id="clip_part_2",
                    media_id="ref_b",
                    source_in=0.5,
                    source_out=2.0,
                    timeline_start=1.5,
                    duration=1.5,
                ),
            ],
        )

        out_path = self.fixture_dir / "rendered_two_clip_sequence.mp4"
        result = render_ffmpeg_mp4(plan, out_path, overwrite=True, strict=False)

        # Assert render result
        self.assertTrue(out_path.exists())
        self.assertEqual(result.width, 1080)
        self.assertEqual(result.height, 1920)
        self.assertEqual(result.fps, 30.0)
        self.assertEqual(result.video_codec, "h264")
        self.assertEqual(result.audio_codec, "aac")
        self.assertAlmostEqual(result.duration_seconds, 3.0, places=2)
        self.assertGreater(result.file_size_bytes, 10000)
        self.assertGreater(result.render_time_seconds, 0.0)

        # Probe file via ffprobe directly
        meta = probe_media(out_path)
        self.assertEqual(meta.video_streams[0].width, 1080)
        self.assertEqual(meta.video_streams[0].height, 1920)
        self.assertEqual(meta.video_streams[0].codec_name, "h264")
        self.assertEqual(meta.audio_streams[0].codec_name, "aac")
        self.assertAlmostEqual(meta.duration_seconds, 3.0, places=2)

        # Full FFmpeg bitstream decode check (zero errors)
        decode_proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(out_path), "-f", "null", "-"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(decode_proc.returncode, 0, f"Decode check failed: {decode_proc.stderr}")

    def test_07_render_clip_without_audio(self):
        """Verify rendering a clip that has no audio stream produces valid video."""
        plan = EditPlan(
            plan_id="plan_no_audio",
            title="Video Only Plan",
            settings=TimelineSettings(
                target_resolution=Resolution(width=1080, height=1920),
                fps=30.0,
            ),
            media_references={
                "ref_no_audio": MediaReference(
                    media_id="ref_no_audio",
                    file_path=self.clip_no_audio_path,
                    file_name="clip_no_audio.mp4",
                    duration_seconds=2.0,
                    has_video=True,
                    has_audio=False,
                )
            },
            clips=[
                ClipPlan(
                    id="clip_silent",
                    media_id="ref_no_audio",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
        )

        out_path = self.fixture_dir / "rendered_video_only.mp4"
        result = render_ffmpeg_mp4(plan, out_path, overwrite=True)

        self.assertTrue(out_path.exists())
        self.assertEqual(result.width, 1080)
        self.assertEqual(result.height, 1920)
        self.assertEqual(result.video_codec, "h264")
        self.assertIsNone(result.audio_codec)
        self.assertAlmostEqual(result.duration_seconds, 1.0, places=2)

        # Verify decode
        decode_proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(out_path), "-f", "null", "-"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(decode_proc.returncode, 0)

    def test_08_corrupt_media_raises_error(self):
        """Verify preflight rejects corrupt media files with an FFmpegExportError."""
        corrupt_file = self.fixture_dir / "corrupt_dummy.mp4"
        corrupt_file.write_bytes(b"This is definitely not an MP4 container header!")

        plan = EditPlan(
            plan_id="plan_corrupt",
            title="Corrupt Plan",
            media_references={
                "bad_media": MediaReference(
                    media_id="bad_media",
                    file_path=corrupt_file,
                    file_name="corrupt_dummy.mp4",
                    duration_seconds=1.0,
                )
            },
            clips=[
                ClipPlan(
                    id="c1",
                    media_id="bad_media",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
        )

        with self.assertRaises(FFmpegExportError):
            plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True)

    def test_09_multitrack_overlay_warning_and_strict(self):
        """Verify multitrack clips raise UnsupportedFeatureError under strict=True or emit warnings."""
        plan = EditPlan(
            plan_id="plan_multitrack",
            title="Multi-Track Plan",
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
                    id="c_v1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                    track="V1",
                ),
                ClipPlan(
                    id="c_v2",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.5,
                    duration=1.0,
                    track="V2",
                ),
            ],
        )

        # strict=True raises
        with self.assertRaises(UnsupportedFeatureError):
            plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True, strict=True)

        # strict=False emits warning
        rp = plan_ffmpeg_render(plan, self.fixture_dir / "out.mp4", overwrite=True, strict=False)
        warning_codes = [w.code for w in rp.warnings]
        self.assertIn("MULTITRACK_OVERLAY_UNSUPPORTED", warning_codes)

    def test_10_empty_plan_and_invalid_settings(self):
        """Verify empty plan and invalid dimensions are rejected."""
        empty_plan = EditPlan(plan_id="empty", title="Empty Plan")
        with self.assertRaises(FFmpegExportError):
            plan_ffmpeg_render(empty_plan, self.fixture_dir / "out.mp4", overwrite=True)

    def test_11_secondary_audio_mixing_and_ducking(self):
        """Verify secondary audio track with gain, fade, and ducking generates valid filtergraph and renders."""
        out_path = self.fixture_dir / "out_audio_mix.mp4"
        if out_path.exists():
            out_path.unlink()

        plan = EditPlan(
            plan_id="plan_mix",
            title="Audio Mix Plan",
            media_references={
                "ref_a": MediaReference(
                    media_id="ref_a",
                    file_path=self.clip_a_path,
                    file_name="clip_a.mp4",
                    duration_seconds=2.0,
                ),
                "ref_music": MediaReference(
                    media_id="ref_music",
                    file_path=self.clip_b_path,
                    file_name="clip_b.mp4",
                    duration_seconds=2.0,
                ),
            },
            clips=[
                ClipPlan(
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                )
            ],
            audio_tracks=[
                AudioTrackPlan(
                    id="bgm_01",
                    media_id="ref_music",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                    track="A2",
                    gain_db=-18.0,
                    fade=AudioFade(fade_in_seconds=0.5, fade_out_seconds=0.5),
                    ducking_envelope={"enabled": True},
                )
            ],
        )

        rp = plan_ffmpeg_render(plan, out_path, overwrite=True)
        self.assertIn("sidechaincompress", rp.filtergraph)
        self.assertIn("amix=inputs=2", rp.filtergraph)
        self.assertIn("afade=t=in", rp.filtergraph)
        self.assertIn("afade=t=out", rp.filtergraph)

        # Execute render and verify result
        res = render_ffmpeg_mp4(plan, out_path, overwrite=True)
        self.assertTrue(out_path.exists())
        self.assertGreater(res.file_size_bytes, 0)
        self.assertEqual(res.width, 1080)
        self.assertEqual(res.height, 1920)

    def test_12_punch_in_zoom_filtergraph(self):
        """Verify clip with zoom tag introduces crop filter in filtergraph."""
        out_path = self.fixture_dir / "out_zoom.mp4"
        plan = EditPlan(
            plan_id="plan_zoom",
            title="Zoom Plan",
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
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                    tags=["zoom:1.15"],
                )
            ],
        )
        rp = plan_ffmpeg_render(plan, out_path, overwrite=True)
        self.assertIn("crop=in_w/1.1500:in_h/1.1500", rp.filtergraph)

    def test_13_burn_subtitles_filtergraph(self):
        """Verify subtitle file burning connects intermediate filter labels and renders cleanly."""
        out_path = self.fixture_dir / "out_sub_burn.mp4"
        sub_file = self.fixture_dir / "test_burn.srt"
        sub_file.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello Subtitle\n", encoding="utf-8")

        plan = EditPlan(
            plan_id="plan_sub",
            title="Sub Plan",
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
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
        )
        rp = plan_ffmpeg_render(plan, out_path, overwrite=True, subtitle_file=sub_file)
        self.assertIn("subtitles=", rp.filtergraph)
        self.assertIn("[pre_sub_v]", rp.filtergraph)

        res = render_ffmpeg_mp4(plan, out_path, overwrite=True, subtitle_file=sub_file)
        self.assertTrue(out_path.exists())
        self.assertGreater(res.file_size_bytes, 0)

    def test_14_continuous_zoom_filtergraph(self):
        """Verify continuous zoom generates zoompan filter expressions across sequential clips."""
        out_path = self.fixture_dir / "out_cont_zoom.mp4"
        plan = EditPlan(
            plan_id="plan_cont_zoom",
            title="Continuous Zoom Plan",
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
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                ),
                ClipPlan(
                    id="c2",
                    media_id="ref_a",
                    source_in=1.0,
                    source_out=2.0,
                    timeline_start=1.0,
                    duration=1.0,
                ),
            ],
        )
        rp = plan_ffmpeg_render(plan, out_path, overwrite=True, enable_continuous_zoom=True)
        self.assertIn("scale=eval=frame:", rp.filtergraph)
        self.assertIn("flags=bicubic", rp.filtergraph)
        self.assertIn("3*pow(n/", rp.filtergraph)
        # Ensure continuity: first clip ends at scale > 1.0, second clip starts at that same scale
        self.assertIn("1.0000+(0.0080)", rp.filtergraph)
        self.assertIn("1.0080+(0.0080)", rp.filtergraph)

    def test_15_overlay_filtergraph_and_render(self):
        """Verify overlay plan introduces loop, fade, and overlay filters and renders cleanly."""
        out_path = self.fixture_dir / "out_overlay.mp4"
        overlay = OverlayPlan(
            id="test_ov_1",
            source_path=self.overlay_png_path,
            timeline_start=0.20,
            duration=0.60,
            layer=2,
            position=OverlayPosition(x="(W-w)/2", y="220"),
            transition=OverlayTransition(type="fade", duration_seconds=0.10),
            asset_title="Test Red Square Overlay",
        )
        plan = EditPlan(
            plan_id="plan_overlay",
            title="Overlay Test Plan",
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
                    id="c1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.0,
                    timeline_start=0.0,
                    duration=1.0,
                )
            ],
            overlays=[overlay],
        )
        rp = plan_ffmpeg_render(plan, out_path, overwrite=True)
        self.assertIn("loop=loop=24:size=1:start=0", rp.filtergraph)
        self.assertIn("fade=t=in:st=0.2000:d=0.1000:alpha=1", rp.filtergraph)
        self.assertIn("fade=t=out:st=0.7000:d=0.1000:alpha=1", rp.filtergraph)
        self.assertIn("overlay=x=(W-w)/2:y=220:eof_action=pass:enable='between(t,0.2000,0.8000)'", rp.filtergraph)

        res = render_ffmpeg_mp4(plan, out_path, overwrite=True)
        self.assertTrue(out_path.exists())
        self.assertGreater(res.file_size_bytes, 0)
        self.assertEqual(res.width, 1080)
        self.assertEqual(res.height, 1920)


if __name__ == "__main__":
    unittest.main()
