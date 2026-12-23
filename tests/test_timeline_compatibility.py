"""
tests/test_timeline_compatibility.py — OpenTimelineIO & FCP7 XML Compatibility Tests

Tests verified under Phase 2C.2 Group 3 for AI Video Studio:
1. OpenTimelineIO installation and version check.
2. FCP7 XML adapter registration in OTIO plugin manifest.
3. Native OTIO timeline creation, clip ordering, and serialization round-trip.
4. Final Cut Pro 7 XML (<xmeml>) export with vertical 1080x1920 sequence metadata and round-trip verification.
"""

import os
import pathlib
import unittest
import opentimelineio as otio
from opentimelineio.opentime import RationalTime, TimeRange


class TestTimelineCompatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = pathlib.Path("jobs/test_group3").resolve()
        cls.test_dir.mkdir(parents=True, exist_ok=True)
        cls.rate = 30.0

    def test_01_otio_version(self):
        """Verify OpenTimelineIO is installed and at expected version."""
        self.assertTrue(hasattr(otio, "__version__"))
        self.assertEqual(otio.__version__, "0.18.1")

    def test_02_fcp_adapter_registered(self):
        """Verify fcp_xml adapter is registered and available."""
        available = otio.adapters.available_adapter_names()
        self.assertIn(
            "fcp_xml",
            available,
            f"fcp_xml adapter not found in available adapters: {available}",
        )
        adapter = otio.adapters.from_name("fcp_xml")
        self.assertEqual(adapter.name, "fcp_xml")

    def test_03_native_otio_roundtrip(self):
        """Create and verify a native OTIO timeline with 2 sequential clips."""
        media_ref1 = otio.schema.ExternalReference(
            target_url="file:///D:/Documents/AI-Video-Studio/jobs/test_group3/scene1.mp4",
            available_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(45, self.rate)
            ),
        )
        clip1 = otio.schema.Clip(
            name="synthetic_scene_01",
            media_reference=media_ref1,
            source_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(45, self.rate)
            ),
        )

        media_ref2 = otio.schema.ExternalReference(
            target_url="file:///D:/Documents/AI-Video-Studio/jobs/test_group3/scene2.mp4",
            available_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(60, self.rate)
            ),
        )
        clip2 = otio.schema.Clip(
            name="synthetic_scene_02",
            media_reference=media_ref2,
            source_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(60, self.rate)
            ),
        )

        v_track = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
        v_track.append(clip1)
        v_track.append(clip2)

        timeline = otio.schema.Timeline(name="Test_OTIO_Timeline")
        timeline.tracks.append(v_track)

        otio_path = self.test_dir / "unit_test_timeline.otio"
        otio.adapters.write_to_file(timeline, str(otio_path))
        self.assertTrue(otio_path.exists())

        # Reopen and assert
        reloaded = otio.adapters.read_from_file(str(otio_path))
        self.assertEqual(reloaded.name, "Test_OTIO_Timeline")
        self.assertEqual(len(reloaded.video_tracks()), 1)
        clips = list(reloaded.video_tracks()[0])
        self.assertEqual(len(clips), 2)
        self.assertEqual(clips[0].name, "synthetic_scene_01")
        self.assertEqual(clips[1].name, "synthetic_scene_02")
        self.assertEqual(clips[0].duration().value, 45.0)
        self.assertEqual(clips[1].duration().value, 60.0)
        self.assertEqual(reloaded.duration().value, 105.0)
        self.assertEqual(reloaded.duration().rate, 30.0)

    def test_04_fcp7_xml_export_and_roundtrip(self):
        """Export multi-track vertical sequence to FCP7 XML and verify round-trip."""
        scene1_uri = (self.test_dir / "scene1.mp4").as_uri()
        scene2_uri = (self.test_dir / "scene2.mp4").as_uri()

        # Video track
        v_ref1 = otio.schema.ExternalReference(
            target_url=scene1_uri,
            available_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(45, self.rate)
            ),
        )
        v_clip1 = otio.schema.Clip(
            name="scene1",
            media_reference=v_ref1,
            source_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(45, self.rate)
            ),
        )

        v_ref2 = otio.schema.ExternalReference(
            target_url=scene2_uri,
            available_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(60, self.rate)
            ),
        )
        v_clip2 = otio.schema.Clip(
            name="scene2",
            media_reference=v_ref2,
            source_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(60, self.rate)
            ),
        )

        v_track = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
        v_track.append(v_clip1)
        v_track.append(v_clip2)

        # Audio track
        a_ref1 = otio.schema.ExternalReference(
            target_url=scene1_uri,
            available_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(45, self.rate)
            ),
        )
        a_clip1 = otio.schema.Clip(
            name="scene1_audio",
            media_reference=a_ref1,
            source_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(45, self.rate)
            ),
        )

        a_ref2 = otio.schema.ExternalReference(
            target_url=scene2_uri,
            available_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(60, self.rate)
            ),
        )
        a_clip2 = otio.schema.Clip(
            name="scene2_audio",
            media_reference=a_ref2,
            source_range=TimeRange(
                RationalTime(0, self.rate), RationalTime(60, self.rate)
            ),
        )

        a_track = otio.schema.Track(name="A1", kind=otio.schema.TrackKind.Audio)
        a_track.append(a_clip1)
        a_track.append(a_clip2)

        timeline = otio.schema.Timeline(name="AI_Studio_Vertical_AV_Sequence")
        timeline.tracks.append(v_track)
        timeline.tracks.append(a_track)

        # Explicit vertical 1080x1920 30fps format metadata
        timeline.metadata["fcp_xml"] = {
            "media": {
                "video": {
                    "format": {
                        "samplecharacteristics": {
                            "width": "1080",
                            "height": "1920",
                            "pixelaspectratio": "square",
                            "anamorphic": "FALSE",
                        }
                    }
                }
            }
        }

        xml_path = self.test_dir / "unit_test_sequence.xml"
        otio.adapters.write_to_file(timeline, str(xml_path), adapter_name="fcp_xml")
        self.assertTrue(xml_path.exists())

        # Inspect generated XML content
        xml_content = xml_path.read_text(encoding="utf-8")
        self.assertIn('<xmeml version="4">', xml_content)
        self.assertIn("<width>1080</width>", xml_content)
        self.assertIn("<height>1920</height>", xml_content)
        self.assertIn("<timebase>30</timebase>", xml_content)
        self.assertIn("scene1.mp4", xml_content)
        self.assertIn("scene2.mp4", xml_content)

        # Roundtrip read
        rt = otio.adapters.read_from_file(str(xml_path), adapter_name="fcp_xml")
        self.assertEqual(rt.name, "AI_Studio_Vertical_AV_Sequence")
        self.assertEqual(len(rt.video_tracks()), 1)
        self.assertEqual(len(rt.audio_tracks()), 1)
        self.assertEqual(rt.duration().value, 105.0)
        self.assertEqual(rt.duration().rate, 30.0)
        self.assertAlmostEqual(rt.duration().to_seconds(), 3.5, places=2)

        rt_clips = list(rt.video_tracks()[0])
        self.assertEqual(len(rt_clips), 2)
        self.assertEqual(rt_clips[0].name, "scene1")
        self.assertEqual(rt_clips[1].name, "scene2")
        self.assertEqual(rt_clips[0].duration().value, 45.0)
        self.assertEqual(rt_clips[1].duration().value, 60.0)


if __name__ == "__main__":
    unittest.main()
