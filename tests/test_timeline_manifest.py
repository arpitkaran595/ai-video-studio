"""
tests/test_timeline_manifest.py — Edit Plan & Timeline Manifest Engine Test Suite

Covers:
1. Valid minimal edit plan and JSON round-trip serialization.
2. File-based manifest saving and loading.
3. Timestamp validation: rejection of negative, NaN, infinite, and zero durations.
4. Source range validity (source_out > source_in) and duration consistency within tolerance.
5. Caption and word-level timing validation.
6. Multi-track support and intentional clip/audio overlays.
7. Deterministic sorting and ordering across visual, audio, and caption tracks.
8. Conversion adapter from TranscriptionResult into timeline CaptionCues.
9. Safe handling of empty transcripts and segments without word timestamps.
10. Unsupported schema versions and malformed JSON error classification.
11. Candidate cut point creation from scene detection boundaries.
12. Unregistered media reference validation.
"""

import math
import pathlib
import unittest

from core.analyzer.models import (
    MediaMetadata,
    SegmentInfo,
    TranscriptionResult,
    VideoStreamInfo,
    WordInfo,
)
from core.timeline import (
    AudioFade,
    AudioTrackPlan,
    CandidateCutPoint,
    CaptionCue,
    CaptionStyle,
    ClipPlan,
    EditPlan,
    ManifestValidationError,
    MediaReference,
    Resolution,
    TimelineSettings,
    UnsupportedSchemaVersionError,
    WordCue,
    edit_plan_from_json,
    edit_plan_to_json,
    load_edit_plan_manifest,
    media_metadata_to_reference,
    save_edit_plan_manifest,
    scene_cuts_to_candidate_points,
    transcription_to_caption_cues,
)


class TestTimelineManifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = pathlib.Path("jobs/test_phase3_3").resolve()
        cls.test_dir.mkdir(parents=True, exist_ok=True)

    def test_01_valid_minimal_edit_plan_and_json_roundtrip(self):
        """Create a valid EditPlan, verify durations, and test JSON round-trip."""
        media_ref = MediaReference(
            media_id="media_01",
            file_path=pathlib.Path("media/raw_inputs/scene1.mp4"),
            file_name="scene1.mp4",
            duration_seconds=10.0,
            width=1080,
            height=1920,
            fps=30.0,
        )

        clip = ClipPlan(
            id="clip_1",
            media_id="media_01",
            source_in=0.0,
            source_out=3.5,
            timeline_start=0.0,
            duration=3.5,
            track="V1",
        )

        audio = AudioTrackPlan(
            id="audio_1",
            media_id="media_01",
            source_in=0.0,
            source_out=3.5,
            timeline_start=0.0,
            duration=3.5,
            track="A1",
        )

        caption = CaptionCue(
            id="cue_1",
            timeline_start=0.5,
            timeline_end=2.0,
            text="AI Video Studio foundation",
            words=[
                WordCue(word="AI", start=0.5, end=0.8, probability=0.95),
                WordCue(word="Video", start=0.8, end=1.2, probability=0.92),
                WordCue(word="Studio", start=1.2, end=2.0, probability=0.98),
            ],
        )

        plan = EditPlan(
            plan_id="plan_test_01",
            title="Unit Test Plan",
            settings=TimelineSettings(target_resolution=Resolution(width=1080, height=1920), fps=30.0),
            media_references={"media_01": media_ref},
            clips=[clip],
            audio_tracks=[audio],
            captions=[caption],
        )

        # Durations
        self.assertEqual(plan.total_duration_seconds, 3.5)
        self.assertEqual(plan.total_duration_frames, 105)  # 3.5 * 30

        # JSON Round-trip
        json_str = edit_plan_to_json(plan)
        reloaded = edit_plan_from_json(json_str)

        self.assertEqual(reloaded.plan_id, plan.plan_id)
        self.assertEqual(len(reloaded.clips), 1)
        self.assertEqual(reloaded.clips[0].id, "clip_1")
        self.assertEqual(reloaded.clips[0].duration, 3.5)
        self.assertEqual(len(reloaded.audio_tracks), 1)
        self.assertEqual(len(reloaded.captions), 1)
        self.assertEqual(len(reloaded.captions[0].words), 3)

    def test_02_manifest_file_save_and_load(self):
        """Save EditPlan to disk and reload from file."""
        plan = EditPlan(
            plan_id="file_plan_01",
            title="File I/O Test",
            clips=[],
        )

        target_file = self.test_dir / "test_manifest.json"
        saved_path = save_edit_plan_manifest(plan, target_file)
        self.assertTrue(saved_path.exists())

        loaded_plan = load_edit_plan_manifest(target_file)
        self.assertEqual(loaded_plan.plan_id, "file_plan_01")
        self.assertEqual(loaded_plan.schema_version, "1.0.0")

    def test_03_invalid_negative_infinite_nan_timestamps(self):
        """Ensure negative, NaN, and infinite timestamps trigger validation errors."""
        # Negative source_in
        with self.assertRaises(ValueError):
            ClipPlan(id="c1", media_id="m1", source_in=-1.0, source_out=2.0, timeline_start=0.0, duration=3.0)

        # NaN source_in
        with self.assertRaises(ValueError):
            ClipPlan(id="c1", media_id="m1", source_in=float("nan"), source_out=2.0, timeline_start=0.0, duration=2.0)

        # Infinite duration
        with self.assertRaises(ValueError):
            ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=0.0, duration=float("inf"))

        # Negative timeline_start on AudioTrackPlan
        with self.assertRaises(ValueError):
            AudioTrackPlan(id="a1", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=-0.5, duration=2.0)

        # NaN on CaptionCue
        with self.assertRaises(ValueError):
            CaptionCue(id="cap1", timeline_start=0.0, timeline_end=float("nan"), text="test")

        # Negative start on WordCue
        with self.assertRaises(ValueError):
            WordCue(word="test", start=-0.1, end=0.5)

    def test_04_invalid_source_ranges_and_duration_mismatch(self):
        """Verify source_out > source_in and duration consistency checking."""
        # source_out <= source_in
        with self.assertRaises(ValueError):
            ClipPlan(id="c1", media_id="m1", source_in=5.0, source_out=3.0, timeline_start=0.0, duration=2.0)

        with self.assertRaises(ValueError):
            ClipPlan(id="c1", media_id="m1", source_in=5.0, source_out=5.0, timeline_start=0.0, duration=0.1)

        # Duration mismatch: source interval is 3.0s, but duration is specified as 5.0s
        with self.assertRaises(ValueError):
            ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=3.0, timeline_start=0.0, duration=5.0)

        # Valid with speed factor (source interval 4.0s @ 2.0x speed = 2.0s duration)
        clip_fast = ClipPlan(
            id="c_fast",
            media_id="m1",
            source_in=0.0,
            source_out=4.0,
            timeline_start=0.0,
            duration=2.0,
            speed=2.0,
        )
        self.assertEqual(clip_fast.duration, 2.0)

        # Audio duration mismatch
        with self.assertRaises(ValueError):
            AudioTrackPlan(id="a1", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=0.0, duration=10.0)

    def test_05_caption_and_word_cue_timing_validation(self):
        """Verify caption and word timing bounds and probabilities."""
        # timeline_end <= timeline_start
        with self.assertRaises(ValueError):
            CaptionCue(id="cue_err", timeline_start=2.0, timeline_end=1.5, text="Reverse time")

        # Word end < start
        with self.assertRaises(ValueError):
            WordCue(word="bad", start=2.0, end=1.0)

        # Word probability out of range
        with self.assertRaises(ValueError):
            WordCue(word="bad", start=0.0, end=1.0, probability=1.5)

    def test_06_multiple_tracks_and_intentional_overlapping_clips(self):
        """Verify explicit multi-track overlay support (e.g. V1 main, V2 b-roll)."""
        m_ref = MediaReference(media_id="m1", file_path=pathlib.Path("clip.mp4"), file_name="clip.mp4", duration_seconds=10.0)

        v1 = ClipPlan(id="v1_main", media_id="m1", source_in=0.0, source_out=5.0, timeline_start=0.0, duration=5.0, track="V1")
        v2 = ClipPlan(id="v2_broll", media_id="m1", source_in=1.0, source_out=3.0, timeline_start=1.0, duration=2.0, track="V2")

        a1 = AudioTrackPlan(id="a1_dialogue", media_id="m1", source_in=0.0, source_out=5.0, timeline_start=0.0, duration=5.0, track="A1")
        a2 = AudioTrackPlan(id="a2_music", media_id="m1", source_in=0.0, source_out=8.0, timeline_start=0.0, duration=8.0, track="A2", gain_db=-12.0)

        plan = EditPlan(
            plan_id="multi_track_plan",
            media_references={"m1": m_ref},
            clips=[v1, v2],
            audio_tracks=[a1, a2],
        )

        self.assertEqual(len(plan.clips), 2)
        self.assertEqual(len(plan.audio_tracks), 2)
        # Total duration is driven by A2 (8.0s)
        self.assertEqual(plan.total_duration_seconds, 8.0)

    def test_07_deterministic_serialization_ordering(self):
        """Verify with_deterministic_order() sorts clips, audio, captions chronologically."""
        c_late = ClipPlan(id="c2", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=5.0, duration=2.0, track="V1")
        c_early = ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=1.0, duration=2.0, track="V1")

        a_late = AudioTrackPlan(id="a2", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=4.0, duration=2.0, track="A1")
        a_early = AudioTrackPlan(id="a1", media_id="m1", source_in=0.0, source_out=2.0, timeline_start=0.0, duration=2.0, track="A1")

        cap_late = CaptionCue(id="cap2", timeline_start=6.0, timeline_end=8.0, text="Late")
        cap_early = CaptionCue(id="cap1", timeline_start=2.0, timeline_end=4.0, text="Early")

        plan = EditPlan(
            plan_id="sort_plan",
            clips=[c_late, c_early],
            audio_tracks=[a_late, a_early],
            captions=[cap_late, cap_early],
        )

        sorted_plan = plan.with_deterministic_order()
        self.assertEqual([c.id for c in sorted_plan.clips], ["c1", "c2"])
        self.assertEqual([a.id for a in sorted_plan.audio_tracks], ["a1", "a2"])
        self.assertEqual([cap.id for cap in sorted_plan.captions], ["cap1", "cap2"])

    def test_08_conversion_from_transcription_result(self):
        """Convert a TranscriptionResult with word timestamps into timeline CaptionCues."""
        words_seg1 = [
            WordInfo(word="Welcome", start=0.0, end=0.4, probability=0.9),
            WordInfo(word="to", start=0.4, end=0.6, probability=0.95),
            WordInfo(word="Studio", start=0.6, end=1.2, probability=0.99),
        ]
        seg1 = SegmentInfo(id=1, start=0.0, end=1.2, text="Welcome to Studio", words=words_seg1)
        seg2 = SegmentInfo(id=2, start=1.5, end=2.8, text="Next phrase", words=[])

        transcription = TranscriptionResult(
            source_path=pathlib.Path("test.mp4"),
            language="en",
            language_probability=0.99,
            duration_seconds=3.0,
            text="Welcome to Studio Next phrase",
            segments=[seg1, seg2],
            word_count=3,
        )

        # Apply a 2.0s timeline offset
        cues = transcription_to_caption_cues(transcription, timeline_offset=2.0)

        self.assertEqual(len(cues), 2)
        # Cue 1 offset: 0.0 + 2.0 = 2.0s, end: 1.2 + 2.0 = 3.2s
        self.assertEqual(cues[0].timeline_start, 2.0)
        self.assertEqual(cues[0].timeline_end, 3.2)
        self.assertEqual(len(cues[0].words), 3)
        self.assertEqual(cues[0].words[0].word, "Welcome")
        self.assertEqual(cues[0].words[0].start, 2.0)
        self.assertEqual(cues[0].words[0].end, 2.4)

        # Cue 2 without words
        self.assertEqual(cues[1].timeline_start, 3.5)
        self.assertEqual(cues[1].timeline_end, 4.8)
        self.assertEqual(len(cues[1].words), 0)

    def test_09_empty_transcription_and_missing_word_timestamps(self):
        """Ensure empty transcripts produce clean empty cue lists without errors."""
        empty_trans = TranscriptionResult(
            source_path=pathlib.Path("empty.wav"),
            language="en",
            duration_seconds=0.0,
            text="",
            segments=[],
            word_count=0,
        )
        cues = transcription_to_caption_cues(empty_trans)
        self.assertEqual(cues, [])

    def test_10_unsupported_manifest_versions_and_malformed_json(self):
        """Test error handling for malformed JSON and unsupported schema versions."""
        # Malformed JSON
        with self.assertRaises(ManifestValidationError):
            edit_plan_from_json("{broken_json: true,}")

        # Missing schema_version
        with self.assertRaises(ManifestValidationError):
            edit_plan_from_json('{"plan_id": "test"}')

        # Unsupported schema version 2.0.0
        with self.assertRaises(UnsupportedSchemaVersionError):
            edit_plan_from_json('{"schema_version": "2.0.0", "plan_id": "test"}')

    def test_11_candidate_cut_points_adapter(self):
        """Convert scene cut timestamps into candidate cut points without enforcing mandatory edits."""
        scene_cuts = [1.25, 4.5, 7.8]
        scores = [0.95, 0.8, 0.99]

        candidates = scene_cuts_to_candidate_points(scene_cuts, confidence_scores=scores)
        self.assertEqual(len(candidates), 3)
        self.assertEqual(candidates[0].timestamp_seconds, 1.25)
        self.assertEqual(candidates[0].source, "scene_detection")
        self.assertEqual(candidates[0].score, 0.95)

        # Adding to edit plan
        plan = EditPlan(
            plan_id="candidate_plan",
            candidate_cut_points=candidates,
        )
        self.assertEqual(len(plan.candidate_cut_points), 3)
        self.assertEqual(len(plan.clips), 0)  # Candidates do not force clips!

    def test_12_unregistered_media_id_validation(self):
        """Verify referencing an unregistered media_id triggers a validation error."""
        m_ref = MediaReference(media_id="media_alpha", file_path=pathlib.Path("a.mp4"), file_name="a.mp4", duration_seconds=5.0)
        clip_invalid = ClipPlan(id="c1", media_id="media_ghost", source_in=0.0, source_out=2.0, timeline_start=0.0, duration=2.0)

        with self.assertRaises(ValueError):
            EditPlan(
                plan_id="bad_ref_plan",
                media_references={"media_alpha": m_ref},
                clips=[clip_invalid],
            )


if __name__ == "__main__":
    unittest.main()
