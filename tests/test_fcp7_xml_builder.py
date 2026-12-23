"""
tests/test_fcp7_xml_builder.py — Tests for Canonical EditPlan to FCP7 XML Exporter

Verifies:
1. Rate info determination for integer and NTSC fractional frame rates.
2. Windows pathurl formatting with 'file://localhost/', unencoded drive colons, and escaped spaces.
3. Preflight validation of missing media files on disk with actionable errors.
4. Preflight validation of empty plans and invalid settings.
5. End-to-end multi-track vertical sequence export (V1, V2, A1, A2).
6. OpenTimelineIO (OTIO) round-trip parsing of the generated FCP7 XML.
7. Explicit warning generation for unsupported EditPlan features (captions, speed, fades, ducking, gain).
8. Detection of overlapping clips on the same track.
9. Deterministic, byte-reproducible XML output.
"""

import pathlib
import subprocess
import unittest
import xml.etree.ElementTree as ET

import opentimelineio as otio

from core.exporters.fcp7_xml_builder import (
    ExportMediaNotFoundError,
    ExportValidationError,
    FCP7ExportError,
    FCP7ExportResult,
    FCP7ExportWarning,
    FCP7XMLBuilder,
    build_fcp7_xml,
    export_fcp7_xml,
    format_fcp7_pathurl,
    get_fcp7_rate_info,
)
from core.timeline.models import (
    AudioFade,
    AudioTrackPlan,
    CaptionCue,
    ClipPlan,
    EditPlan,
    MediaReference,
    Resolution,
    TimelineSettings,
    WordCue,
)


class TestFCP7XMLBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Prepare synthetic test fixtures in jobs/test_phase3_4a/."""
        cls.fixture_dir = pathlib.Path("jobs/test_phase3_4a").resolve()
        cls.fixture_dir.mkdir(parents=True, exist_ok=True)

        cls.clip_a_path = cls.fixture_dir / "clip_a.mp4"
        cls.clip_b_path = cls.fixture_dir / "clip_b.mp4"

        # Generate synthetic clips if not already present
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

    def test_01_rate_info_determination(self):
        """Verify timebase and NTSC flag mapping for standard and fractional rates."""
        # Standard integer rates
        tb, ntsc = get_fcp7_rate_info(30.0)
        self.assertEqual(tb, 30)
        self.assertEqual(ntsc, "FALSE")

        tb, ntsc = get_fcp7_rate_info(24.0)
        self.assertEqual(tb, 24)
        self.assertEqual(ntsc, "FALSE")

        tb, ntsc = get_fcp7_rate_info(25.0)
        self.assertEqual(tb, 25)
        self.assertEqual(ntsc, "FALSE")

        tb, ntsc = get_fcp7_rate_info(60.0)
        self.assertEqual(tb, 60)
        self.assertEqual(ntsc, "FALSE")

        # NTSC fractional rates
        tb, ntsc = get_fcp7_rate_info(29.97)
        self.assertEqual(tb, 30)
        self.assertEqual(ntsc, "TRUE")

        tb, ntsc = get_fcp7_rate_info(23.976)
        self.assertEqual(tb, 24)
        self.assertEqual(ntsc, "TRUE")

        tb, ntsc = get_fcp7_rate_info(59.94)
        self.assertEqual(tb, 60)
        self.assertEqual(ntsc, "TRUE")

        # Invalid rates
        with self.assertRaises(ExportValidationError):
            get_fcp7_rate_info(0.0)
        with self.assertRaises(ExportValidationError):
            get_fcp7_rate_info(-24.0)

    def test_02_format_fcp7_pathurl(self):
        """Verify path formatting conforms to Premiere Pro 2025 Windows requirements."""
        # Windows path: unencoded colon, 'file://localhost/' prefix
        sample_win = pathlib.Path("D:/Documents/AI-Video-Studio/jobs/scene1.mp4")
        url = format_fcp7_pathurl(sample_win)
        self.assertTrue(url.startswith("file://localhost/"))
        self.assertIn(":/", url)
        self.assertNotIn("%3A", url)
        self.assertNotIn("%3a", url)

        # Path with spaces
        sample_spaces = pathlib.Path("D:/My Video Studio/Export Clips/clip 1.mp4")
        url_spaces = format_fcp7_pathurl(sample_spaces)
        self.assertTrue(url_spaces.startswith("file://localhost/"))
        self.assertIn("My%20Video%20Studio", url_spaces)
        self.assertIn("Export%20Clips", url_spaces)
        self.assertIn("clip%201.mp4", url_spaces)
        self.assertIn(":/", url_spaces)
        self.assertNotIn("%3A", url_spaces)
        self.assertNotIn("%3a", url_spaces)

    def test_03_preflight_missing_media_raises_error(self):
        """Verify that missing media files raise actionable ExportMediaNotFoundError."""
        ghost_path = self.fixture_dir / "non_existent_ghost_file_xyz.mp4"
        self.assertFalse(ghost_path.exists())

        plan = EditPlan(
            plan_id="plan_missing_media",
            title="Missing Media Test",
            media_references={
                "ghost_ref": MediaReference(
                    media_id="ghost_ref",
                    file_path=ghost_path,
                    file_name="non_existent_ghost_file_xyz.mp4",
                    duration_seconds=5.0,
                )
            },
            clips=[
                ClipPlan(
                    id="clip_ghost",
                    media_id="ghost_ref",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                )
            ],
        )

        with self.assertRaises(ExportMediaNotFoundError) as ctx:
            export_fcp7_xml(plan, self.fixture_dir / "should_not_exist.xml")

        err = ctx.exception
        self.assertEqual(err.media_id, "ghost_ref")
        self.assertEqual(err.file_path, ghost_path.resolve())
        self.assertIn("ghost_ref", str(err))
        self.assertIn("non_existent_ghost_file_xyz.mp4", str(err))

    def test_04_preflight_empty_plan_raises_error(self):
        """Verify exporting an empty EditPlan raises ExportValidationError."""
        plan = EditPlan(plan_id="empty_plan", title="Empty Plan")
        with self.assertRaises(ExportValidationError):
            export_fcp7_xml(plan, self.fixture_dir / "empty.xml")

    def test_05_synthetic_multi_track_sequence_export(self):
        """Export a validated multi-track vertical sequence and verify XML structure."""
        plan = EditPlan(
            plan_id="plan_phase3_4a_multitrack",
            title="Vertical Multi-Track Sequence",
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
                    id="clip_base_v1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                    track="V1",
                ),
                ClipPlan(
                    id="clip_overlay_v2",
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
                    id="audio_base_a1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=0.0,
                    duration=2.0,
                    track="A1",
                ),
                AudioTrackPlan(
                    id="audio_overlay_a2",
                    media_id="ref_b",
                    source_in=0.0,
                    source_out=2.0,
                    timeline_start=1.0,
                    duration=2.0,
                    track="A2",
                ),
            ],
        )

        out_xml_path = self.fixture_dir / "synthetic_multitrack_sequence.xml"
        result = export_fcp7_xml(plan, out_xml_path)

        # Assert result summary
        self.assertEqual(result.sequence_name, "Vertical Multi-Track Sequence")
        self.assertEqual(result.total_duration_seconds, 3.0)
        self.assertEqual(result.total_duration_frames, 90)
        self.assertEqual(result.video_track_count, 2)
        self.assertEqual(result.audio_track_count, 2)
        self.assertEqual(result.video_clip_count, 2)
        self.assertEqual(result.audio_clip_count, 2)
        self.assertEqual(len(result.warnings), 0)

        # Parse XML directly
        self.assertTrue(out_xml_path.exists())
        tree = ET.parse(out_xml_path)
        root = tree.getroot()
        self.assertEqual(root.tag, "xmeml")
        self.assertEqual(root.attrib.get("version"), "4")

        # Sequence settings
        sequence = root.find(".//sequence")
        self.assertIsNotNone(sequence)
        self.assertEqual(sequence.findtext("name"), "Vertical Multi-Track Sequence")
        self.assertEqual(sequence.findtext("duration"), "90")
        self.assertEqual(sequence.findtext("rate/timebase"), "30")
        self.assertEqual(sequence.findtext("rate/ntsc"), "FALSE")

        # Video format (vertical 1080x1920)
        sc = sequence.find(".//format/samplecharacteristics")
        self.assertIsNotNone(sc)
        self.assertEqual(sc.findtext("width"), "1080")
        self.assertEqual(sc.findtext("height"), "1920")
        self.assertEqual(sc.findtext("pixelaspectratio"), "square")
        self.assertEqual(sc.findtext("anamorphic"), "FALSE")

        # Video tracks: exactly 2 tracks
        video_tracks = sequence.findall(".//media/video/track")
        self.assertEqual(len(video_tracks), 2)

        # Track V1: clip_base_v1 (0 -> 60)
        v1_items = video_tracks[0].findall("clipitem")
        self.assertEqual(len(v1_items), 1)
        self.assertEqual(v1_items[0].findtext("name"), "clip_base_v1")
        self.assertEqual(v1_items[0].findtext("start"), "0")
        self.assertEqual(v1_items[0].findtext("end"), "60")
        self.assertEqual(v1_items[0].findtext("in"), "0")
        self.assertEqual(v1_items[0].findtext("out"), "60")
        self.assertEqual(v1_items[0].findtext("duration"), "60")

        # Check full file definition in first clipitem
        file_elem = v1_items[0].find("file")
        self.assertIsNotNone(file_elem)
        self.assertEqual(file_elem.attrib.get("id"), "file-1")
        self.assertTrue(file_elem.findtext("pathurl").startswith("file://localhost/"))
        self.assertIn("clip_a.mp4", file_elem.findtext("pathurl"))

        # Track V2: clip_overlay_v2 (30 -> 90)
        v2_items = video_tracks[1].findall("clipitem")
        self.assertEqual(len(v2_items), 1)
        self.assertEqual(v2_items[0].findtext("name"), "clip_overlay_v2")
        self.assertEqual(v2_items[0].findtext("start"), "30")
        self.assertEqual(v2_items[0].findtext("end"), "90")
        self.assertEqual(v2_items[0].findtext("in"), "0")
        self.assertEqual(v2_items[0].findtext("out"), "60")

        # Audio tracks: exactly 2 tracks
        audio_tracks = sequence.findall(".//media/audio/track")
        self.assertEqual(len(audio_tracks), 2)

        # Audio clip 1 (0 -> 60)
        a1_items = audio_tracks[0].findall("clipitem")
        self.assertEqual(len(a1_items), 1)
        self.assertEqual(a1_items[0].findtext("name"), "audio_base_a1")
        self.assertEqual(a1_items[0].findtext("start"), "0")
        self.assertEqual(a1_items[0].findtext("end"), "60")
        # File element in audio should reference file-1 as shallow reference
        a1_file = a1_items[0].find("file")
        self.assertEqual(a1_file.attrib.get("id"), "file-1")
        self.assertIsNone(a1_file.find("pathurl"))  # shallow reference

        # Audio clip 2 (30 -> 90)
        a2_items = audio_tracks[1].findall("clipitem")
        self.assertEqual(len(a2_items), 1)
        self.assertEqual(a2_items[0].findtext("name"), "audio_overlay_a2")
        self.assertEqual(a2_items[0].findtext("start"), "30")
        self.assertEqual(a2_items[0].findtext("end"), "90")

    def test_06_otio_roundtrip_verification(self):
        """Verify OpenTimelineIO successfully parses the generated FCP7 XML."""
        xml_path = self.fixture_dir / "synthetic_multitrack_sequence.xml"
        self.assertTrue(xml_path.exists())

        timeline = otio.adapters.read_from_file(str(xml_path), adapter_name="fcp_xml")

        self.assertEqual(timeline.name, "Vertical Multi-Track Sequence")
        self.assertEqual(timeline.duration().value, 90.0)
        self.assertEqual(timeline.duration().rate, 30.0)

        video_tracks = timeline.video_tracks()
        self.assertEqual(len(video_tracks), 2)

        # Track 1 has 1 clip
        v1_clips = [item for item in video_tracks[0] if isinstance(item, otio.schema.Clip)]
        self.assertEqual(len(v1_clips), 1)
        self.assertEqual(v1_clips[0].name, "clip_base_v1")
        self.assertEqual(v1_clips[0].duration().value, 60.0)

        # Track 2 has 1 clip
        v2_clips = [item for item in video_tracks[1] if isinstance(item, otio.schema.Clip)]
        self.assertEqual(len(v2_clips), 1)
        self.assertEqual(v2_clips[0].name, "clip_overlay_v2")
        self.assertEqual(v2_clips[0].duration().value, 60.0)

        # Audio tracks
        audio_tracks = timeline.audio_tracks()
        self.assertEqual(len(audio_tracks), 2)

    def test_07_deterministic_xml_output(self):
        """Verify re-exporting identical plan produces byte-for-byte identical XML."""
        plan = EditPlan(
            plan_id="plan_deterministic",
            title="Deterministic Test",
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

        p1 = self.fixture_dir / "det_1.xml"
        p2 = self.fixture_dir / "det_2.xml"

        res1 = export_fcp7_xml(plan, p1)
        res2 = export_fcp7_xml(plan, p2)

        bytes1 = p1.read_bytes()
        bytes2 = p2.read_bytes()

        self.assertEqual(bytes1, bytes2)
        self.assertEqual(res1.total_duration_frames, res2.total_duration_frames)

    def test_08_unsupported_features_warnings(self):
        """Verify explicit structured warnings for features FCP7 XML cannot represent."""
        plan = EditPlan(
            plan_id="plan_unsupported_features",
            title="Feature Warnings Test",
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
                    speed=1.5,  # Speed adjustment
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
                    gain_db=-6.0,  # Gain change
                    fade=AudioFade(fade_in_seconds=0.25, fade_out_seconds=0.25),  # Audio fade
                    ducking_envelope={"target": "music", "reduction_db": 12.0},  # Ducking
                )
            ],
            captions=[
                CaptionCue(
                    id="cap_1",
                    timeline_start=0.0,
                    timeline_end=1.0,
                    text="Hello World",
                    words=[
                        WordCue(word="Hello", start=0.0, end=0.5),
                        WordCue(word="World", start=0.5, end=1.0),
                    ],
                )
            ],
        )

        xml_str, warnings = build_fcp7_xml(plan)
        self.assertIn("<xmeml", xml_str)

        warning_codes = {w.code for w in warnings}
        self.assertIn("UNSUPPORTED_CAPTIONS", warning_codes)
        self.assertIn("CLIP_SPEED_MODIFIED", warning_codes)
        self.assertIn("AUDIO_FADE_IGNORED", warning_codes)
        self.assertIn("AUDIO_DUCKING_IGNORED", warning_codes)
        self.assertIn("AUDIO_GAIN_APPROXIMATED", warning_codes)

    def test_09_overlapping_clips_on_same_track_warning(self):
        """Verify warning when clips intentionally or unintentionally overlap on the same track."""
        plan = EditPlan(
            plan_id="plan_overlap_track",
            title="Overlap on Same Track",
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
                    id="clip_part1",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.5,
                    timeline_start=0.0,
                    duration=1.5,
                    track="V1",
                ),
                ClipPlan(
                    id="clip_part2",
                    media_id="ref_a",
                    source_in=0.0,
                    source_out=1.5,
                    timeline_start=1.0,  # Starts before clip_part1 ends at 1.5s
                    duration=1.5,
                    track="V1",
                ),
            ],
        )

        _, warnings = build_fcp7_xml(plan)
        warning_codes = [w.code for w in warnings]
        self.assertIn("OVERLAPPING_CLIPS_ON_SAME_TRACK", warning_codes)


if __name__ == "__main__":
    unittest.main()
