"""
tests.test_refiner — Unit Tests for Proposal Refinement, Cut Splitting, and Subtitles

Verifies deterministic EditPlan refinement:
- Splitting clips at candidate or explicit cut timestamps.
- Frame alignment and discrete snapping.
- Minimum clip duration enforcement (>= 0.5s).
- Duplicate and out-of-bounds timestamp handling.
- Preservation of media references, audio tracks, and caption cues.
- Version increment and approval invalidation in the orchestrator.
- SubRip (.srt) timestamp formatting and file generation.
"""

import shutil
import unittest
from pathlib import Path

from core.orchestrator.engine import PipelineOrchestrator, save_job_state
from core.orchestrator.models import JobConfig, JobState, JobStatus
from core.orchestrator.state_machine import transition_state
from core.timeline.converters import export_captions_to_srt, format_srt_timestamp
from core.timeline.manifest import load_edit_plan_manifest, save_edit_plan_manifest
from core.timeline.models import (
    CandidateCutPoint,
    CaptionCue,
    ClipPlan,
    EditPlan,
    MediaReference,
    Resolution,
    TimelineSettings,
    WordCue,
)
from core.timeline.refiner import RefinementResult, refine_edit_plan_with_cuts


class TestRefinerAndSubtitles(unittest.TestCase):
    """Test suite for timeline refiner and SRT subtitle generation."""

    def setUp(self):
        self.test_dir = Path("jobs/test_refiner_scratch").resolve()
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir, ignore_errors=True)
        self.test_dir.mkdir(parents=True, exist_ok=True)

        self.settings = TimelineSettings(
            fps=30.0,
            target_resolution=Resolution(width=1080, height=1920),
            sample_rate_hz=48000,
        )

        self.media_ref = MediaReference(
            media_id="media_1",
            file_name="test.mp4",
            file_path=Path("D:/Documents/AI-Video-Studio/media/test.mp4"),
            duration_seconds=30.0,
            fps=30.0,
            width=1080,
            height=1920,
            has_audio=True,
        )

        self.clip = ClipPlan(
            id="clip_1",
            media_id="media_1",
            source_in=0.0,
            source_out=30.0,
            timeline_start=0.0,
            duration=30.0,
            track="V1",
        )

        self.candidate_cuts = [
            CandidateCutPoint(timestamp_seconds=5.0, source="scenedetect", score=0.9),
            CandidateCutPoint(timestamp_seconds=10.0, source="speech_pause", score=0.8),
            CandidateCutPoint(timestamp_seconds=20.0, source="scenedetect", score=0.95),
        ]

        self.captions = [
            CaptionCue(
                id="cue_1",
                timeline_start=1.0,
                timeline_end=3.0,
                duration=2.0,
                text="Hello world test",
                words=[
                    WordCue(word="Hello", start=1.0, end=1.5, confidence=0.9),
                    WordCue(word="world", start=1.5, end=2.0, confidence=0.9),
                    WordCue(word="test", start=2.0, end=2.8, confidence=0.9),
                ],
            ),
            CaptionCue(
                id="cue_2",
                timeline_start=6.0,
                timeline_end=8.5,
                duration=2.5,
                text="Second caption cue",
                words=[
                    WordCue(word="Second", start=6.0, end=6.5, confidence=0.95),
                    WordCue(word="caption", start=6.5, end=7.2, confidence=0.95),
                    WordCue(word="cue", start=7.2, end=8.0, confidence=0.95),
                ],
            ),
        ]

        self.plan = EditPlan(
            schema_version="1.0.0",
            plan_id="test_refiner_plan",
            settings=self.settings,
            media_references={"media_1": self.media_ref},
            clips=[self.clip],
            candidate_cut_points=self.candidate_cuts,
            captions=self.captions,
        )

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_01_format_srt_timestamp(self):
        """Verify format_srt_timestamp handles edge cases and milliseconds correctly."""
        self.assertEqual(format_srt_timestamp(0.0), "00:00:00,000")
        self.assertEqual(format_srt_timestamp(1.234), "00:00:01,234")
        self.assertEqual(format_srt_timestamp(65.5), "00:01:05,500")
        self.assertEqual(format_srt_timestamp(3661.045), "01:01:01,045")
        self.assertEqual(format_srt_timestamp(-5.0), "00:00:00,000")

    def test_02_export_captions_to_srt(self):
        """Verify export_captions_to_srt writes standard SubRip subtitle blocks."""
        srt_file = self.test_dir / "test_subs.srt"
        out_path = export_captions_to_srt(self.captions, srt_file)

        self.assertTrue(out_path.is_file())
        content = out_path.read_text(encoding="utf-8")

        # Must have block 1 and block 2
        self.assertIn("1\n00:00:01,000 --> 00:00:03,000\nHello world test", content)
        self.assertIn("2\n00:00:06,000 --> 00:00:08,500\nSecond caption cue", content)

    def test_03_refine_explicit_cuts(self):
        """Verify explicit cut timestamps produce correct contiguous clips."""
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            selected_cut_seconds=[10.0, 20.0],
            min_clip_duration_seconds=0.5,
        )

        self.assertEqual(res.clip_count_before, 1)
        self.assertEqual(res.clip_count_after, 3)
        self.assertEqual(len(res.applied_cuts), 2)
        self.assertEqual(len(res.skipped_cuts), 0)

        refined = res.refined_plan
        self.assertEqual(len(refined.clips), 3)

        # Check clip 1: 0.0 -> 10.0
        self.assertEqual(refined.clips[0].id, "clip_1")
        self.assertAlmostEqual(refined.clips[0].source_in, 0.0)
        self.assertAlmostEqual(refined.clips[0].source_out, 10.0)
        self.assertAlmostEqual(refined.clips[0].timeline_start, 0.0)
        self.assertAlmostEqual(refined.clips[0].duration, 10.0)

        # Check clip 2: 10.0 -> 20.0
        self.assertEqual(refined.clips[1].id, "clip_2")
        self.assertAlmostEqual(refined.clips[1].source_in, 10.0)
        self.assertAlmostEqual(refined.clips[1].source_out, 20.0)
        self.assertAlmostEqual(refined.clips[1].timeline_start, 10.0)
        self.assertAlmostEqual(refined.clips[1].duration, 10.0)

        # Check clip 3: 20.0 -> 30.0
        self.assertEqual(refined.clips[2].id, "clip_3")
        self.assertAlmostEqual(refined.clips[2].source_in, 20.0)
        self.assertAlmostEqual(refined.clips[2].source_out, 30.0)
        self.assertAlmostEqual(refined.clips[2].timeline_start, 20.0)
        self.assertAlmostEqual(refined.clips[2].duration, 10.0)

        # Total duration must equal original duration
        self.assertAlmostEqual(refined.total_duration_seconds, 30.0)
        self.assertEqual(refined.total_duration_frames, 900)

    def test_04_refine_default_behavior(self):
        """Verify default behavior selects visual 'scenedetect' candidate cuts."""
        res = refine_edit_plan_with_cuts(plan=self.plan)

        # Candidate cuts have 2 scenedetect cuts: 5.0 and 20.0
        self.assertEqual(res.clip_count_before, 1)
        self.assertEqual(res.clip_count_after, 3)
        self.assertEqual(len(res.applied_cuts), 2)
        self.assertAlmostEqual(res.applied_cuts[0], 5.0)
        self.assertAlmostEqual(res.applied_cuts[1], 20.0)

    def test_05_refine_source_filter(self):
        """Verify source_filter selects specified candidate cuts or all."""
        # Speech pause filter
        res_speech = refine_edit_plan_with_cuts(plan=self.plan, source_filter="speech_pause")
        self.assertEqual(res_speech.clip_count_after, 2)
        self.assertAlmostEqual(res_speech.applied_cuts[0], 10.0)

        # All cuts filter (5.0, 10.0, 20.0)
        res_all = refine_edit_plan_with_cuts(plan=self.plan, source_filter="all")
        self.assertEqual(res_all.clip_count_after, 4)
        self.assertEqual(len(res_all.applied_cuts), 3)

    def test_06_duplicate_and_out_of_bounds_handling(self):
        """Verify duplicates, negative timestamps, and out-of-range cuts are rejected safely."""
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            selected_cut_seconds=[-2.0, 10.0, 10.0, 35.0, 15.0],
        )

        # Valid cuts: 10.0 and 15.0 (splits into 3 clips: 0-10, 10-15, 15-30)
        self.assertEqual(res.clip_count_after, 3)
        self.assertEqual(len(res.applied_cuts), 2)
        self.assertEqual(len(res.skipped_cuts), 3)

        reasons = [sk["reason"] for sk in res.skipped_cuts]
        self.assertTrue(any("strictly positive" in r for r in reasons))
        self.assertTrue(any("Duplicate" in r for r in reasons))
        self.assertTrue(any("beyond total timeline" in r for r in reasons))

    def test_07_minimum_clip_duration_enforcement(self):
        """Verify cuts creating segments shorter than min_clip_duration are skipped."""
        # Clip is 30s. A cut at 0.3s creates a 0.3s first segment (< 0.5s min).
        # A cut at 29.8s creates a 0.2s last segment (< 0.5s min).
        # A cut at 10.2s after 10.0s creates a 0.2s middle segment (< 0.5s min).
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            selected_cut_seconds=[0.3, 10.0, 10.2, 29.8],
            min_clip_duration_seconds=0.5,
        )

        # Only cut at 10.0 should apply; 0.3, 10.2, and 29.8 violate min duration
        self.assertEqual(len(res.applied_cuts), 1)
        self.assertAlmostEqual(res.applied_cuts[0], 10.0)
        self.assertEqual(len(res.skipped_cuts), 3)
        for sk in res.skipped_cuts:
            self.assertIn("Violates minimum duration", sk["reason"])

    def test_08_preserves_captions_and_media_references(self):
        """Verify refinement preserves captions, audio tracks, and media references."""
        res = refine_edit_plan_with_cuts(plan=self.plan, selected_cut_seconds=[12.0])
        refined = res.refined_plan

        self.assertEqual(len(refined.captions), len(self.plan.captions))
        self.assertEqual(refined.captions[0].text, self.plan.captions[0].text)
        self.assertEqual(len(refined.media_references), len(self.plan.media_references))
        self.assertEqual(refined.media_references["media_1"].media_id, self.plan.media_references["media_1"].media_id)

    def test_09_orchestrator_refine_proposal_cuts_and_backups(self):
        """Verify PipelineOrchestrator.refine_proposal_cuts creates backups and updates state."""
        job_dir = self.test_dir / "job_refine_test"
        job_dir.mkdir(parents=True, exist_ok=True)

        config = JobConfig(job_id="job_refine_test", job_dir=job_dir, input_files=[Path("dummy.mp4")])

        # Save initial plan v1
        plan_file = job_dir / "edit_plan.json"
        save_edit_plan_manifest(self.plan, plan_file)

        state = JobState(
            job_id="job_refine_test",
            config=config,
            status=JobStatus.AWAITING_APPROVAL,
            proposal_version=1,
            edit_plan_path=plan_file,
        )
        save_job_state(state, job_dir / "job_state.json")

        orchestrator = PipelineOrchestrator()

        # Approve proposal version 1 first
        approved_state = orchestrator.approve_proposal(state, proposal_version=1, approved_by="tester")
        self.assertEqual(approved_state.status, JobStatus.APPROVED)
        self.assertEqual(approved_state.approved_proposal_version, 1)

        # Refine cuts: should invalidate approval, increment to v2, and backup v1 files
        new_state, res = orchestrator.refine_proposal_cuts(
            state=approved_state,
            selected_cuts=[10.0, 20.0],
        )

        self.assertEqual(new_state.status, JobStatus.AWAITING_APPROVAL)
        self.assertIsNone(new_state.approved_proposal_version)
        self.assertEqual(new_state.proposal_version, 2)
        self.assertEqual(res.clip_count_after, 3)

        # Check backups exist on disk
        backup_plan = job_dir / "edit_plan_v1.json"
        backup_state = job_dir / "job_state_v1.json"
        self.assertTrue(backup_plan.is_file(), "edit_plan_v1.json backup must exist")
        self.assertTrue(backup_state.is_file(), "job_state_v1.json backup must exist")

        # Load backed up plan to confirm it has 1 clip
        old_plan = load_edit_plan_manifest(backup_plan)
        self.assertEqual(len(old_plan.clips), 1)

        # Load current active plan to confirm it has 3 clips
        current_active = load_edit_plan_manifest(new_state.edit_plan_path)
        self.assertEqual(len(current_active.clips), 3)

    def test_10_dialogue_tightening_preserves_words_and_adds_breath_margin(self):
        """Verify dialogue tightening never cuts into words and retains breath margin."""
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            trim_speech_pauses=True,
            breath_margin_seconds=0.10,
            min_pause_to_trim_seconds=0.30,
        )
        refined = res.refined_plan

        # self.plan has cue_1 ending at word 'test' (2.8s) and cue_2 starting at word 'Second' (6.0s)
        # Raw pause: 6.0 - 2.8 = 3.2s
        # Trim interval: [2.8 + 0.10 = 2.900s, 6.0 - 0.10 = 5.900s]
        # Trim duration: 3.0s (90 frames)
        self.assertEqual(len(res.trimmed_intervals), 1)
        trim = res.trimmed_intervals[0]
        self.assertAlmostEqual(trim["source_in"], 2.900, places=3)
        self.assertAlmostEqual(trim["source_out"], 5.900, places=3)
        self.assertAlmostEqual(trim["duration_seconds"], 3.000, places=3)
        self.assertEqual(trim["preceding_word"], "test")
        self.assertEqual(trim["following_word"], "Second")

        # Verify no words are inside trimmed interval
        for cue in self.plan.captions:
            for w in cue.words:
                self.assertFalse(
                    trim["source_in"] < w.start < trim["source_out"],
                    f"Word start ({w.start}s) falls inside trimmed gap",
                )
                self.assertFalse(
                    trim["source_in"] < w.end < trim["source_out"],
                    f"Word end ({w.end}s) falls inside trimmed gap",
                )

        # Duration saved should be 3.0s
        self.assertAlmostEqual(res.duration_saved_seconds, 3.0, places=3)

    def test_11_dialogue_tightening_frame_snapping(self):
        """Verify all clips and trim boundaries snap exactly to frame boundaries."""
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            trim_speech_pauses=True,
            breath_margin_seconds=0.10,
            min_pause_to_trim_seconds=0.30,
        )
        refined = res.refined_plan
        fps = self.settings.fps

        for c in refined.clips:
            # Duration must be an exact multiple of 1/fps
            dur_frames = c.duration * fps
            self.assertAlmostEqual(dur_frames, round(dur_frames), places=4)
            # Timeline start must be an exact multiple of 1/fps
            start_frames = c.timeline_start * fps
            self.assertAlmostEqual(start_frames, round(start_frames), places=4)

    def test_12_dialogue_tightening_caption_resynchronization(self):
        """Verify caption cues and word timings are shifted and remain valid."""
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            trim_speech_pauses=True,
            breath_margin_seconds=0.10,
            min_pause_to_trim_seconds=0.30,
        )
        refined = res.refined_plan

        self.assertEqual(len(refined.captions), 2)
        c1 = refined.captions[0]
        c2 = refined.captions[1]

        # Cue 1 was before the trim; its start is preserved at 1.0s and its end clamps
        # to the boundary of the kept clip (2.9s) since dead air beyond 2.9s was trimmed
        self.assertAlmostEqual(c1.timeline_start, 1.0, places=3)
        self.assertAlmostEqual(c1.timeline_end, 2.9, places=3)

        # Cue 2 was after the 3.0s trim, so its timeline start shifts by exactly -3.0s:
        # Original: 6.0s -> Shifted: 3.0s
        self.assertAlmostEqual(c2.timeline_start, 3.0, places=3)
        self.assertAlmostEqual(c2.timeline_end, 5.5, places=3)

        # Verify word timings in cue 2 are also shifted by -3.0s
        self.assertAlmostEqual(c2.words[0].start, 3.0, places=3)
        self.assertAlmostEqual(c2.words[0].end, 3.5, places=3)

        # Captions must be monotonic and strictly valid
        self.assertLess(c1.timeline_start, c1.timeline_end)
        self.assertLess(c2.timeline_start, c2.timeline_end)
        self.assertLessEqual(c1.timeline_end, c2.timeline_start)

    def test_13_dialogue_tightening_skips_short_pauses(self):
        """Verify pauses below min_pause_to_trim_seconds are skipped with clear reasons."""
        # Set min_pause to 4.0s (our pause is 3.2s)
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            trim_speech_pauses=True,
            min_pause_to_trim_seconds=4.0,
        )
        self.assertEqual(len(res.trimmed_intervals), 0)
        self.assertEqual(res.duration_saved_seconds, 0.0)
        self.assertEqual(res.clip_count_after, res.clip_count_before)
        self.assertEqual(len(res.skipped_cuts), 1)
        self.assertIn("below min_pause threshold", res.skipped_cuts[0]["reason"])

    def test_14_dialogue_tightening_with_visual_scene_cuts(self):
        """Verify visual scene cuts are preserved when outside trimmed pauses and meet min duration."""
        # candidate_cuts has:
        # 5.0s (scenedetect) -> falls inside the trimmed gap [2.9s -> 5.9s], so swallowed!
        # 20.0s (scenedetect) -> falls inside kept segment [5.9s -> 30.0s], so splits into clips!
        res = refine_edit_plan_with_cuts(
            plan=self.plan,
            trim_speech_pauses=True,
            breath_margin_seconds=0.10,
            min_pause_to_trim_seconds=0.30,
            min_clip_duration_seconds=0.5,
        )
        refined = res.refined_plan

        # Should have 3 clips:
        # Clip 1: [0.0 -> 2.9] (dur 2.9s)
        # Clip 2: [5.9 -> 20.0] (dur 14.1s)
        # Clip 3: [20.0 -> 30.0] (dur 10.0s)
        self.assertEqual(len(refined.clips), 3)
        self.assertAlmostEqual(refined.clips[0].source_in, 0.0, places=3)
        self.assertAlmostEqual(refined.clips[0].source_out, 2.9, places=3)
        self.assertAlmostEqual(refined.clips[1].source_in, 5.9, places=3)
        self.assertAlmostEqual(refined.clips[1].source_out, 20.0, places=3)
        self.assertAlmostEqual(refined.clips[2].source_in, 20.0, places=3)
        self.assertAlmostEqual(refined.clips[2].source_out, 30.0, places=3)

    def test_15_dialogue_tightening_orchestrator_integration(self):
        """Verify PipelineOrchestrator.refine_proposal_cuts with trim_speech_pauses."""
        job_dir = self.test_dir / "job_tighten_test"
        job_dir.mkdir(parents=True, exist_ok=True)
        config = JobConfig(job_id="job_tighten_test", job_dir=job_dir, input_files=[Path("dummy.mp4")])

        plan_file = job_dir / "edit_plan.json"
        save_edit_plan_manifest(self.plan, plan_file)

        state = JobState(
            job_id="job_tighten_test",
            config=config,
            status=JobStatus.AWAITING_APPROVAL,
            proposal_version=1,
            edit_plan_path=plan_file,
        )
        save_job_state(state, job_dir / "job_state.json")

        orchestrator = PipelineOrchestrator()
        new_state, res = orchestrator.refine_proposal_cuts(
            state=state,
            trim_speech_pauses=True,
            breath_margin_seconds=0.10,
            min_pause_to_trim_seconds=0.30,
        )

        self.assertEqual(new_state.status, JobStatus.AWAITING_APPROVAL)
        self.assertEqual(new_state.proposal_version, 2)
        self.assertAlmostEqual(res.duration_saved_seconds, 3.0, places=3)
        self.assertTrue((job_dir / "edit_plan_v1.json").is_file())
        self.assertTrue((job_dir / "job_state_v1.json").is_file())


if __name__ == "__main__":
    unittest.main()
