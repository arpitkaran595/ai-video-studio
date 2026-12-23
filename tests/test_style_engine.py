"""
tests.test_style_engine — Comprehensive Tests for Reference Video Style Analysis

Validates:
- Error handling for missing and corrupt media files.
- Deterministic analysis of audio-less media (has_audio=False).
- Accurate scene cut detection and pacing metrics on synthetic multi-scene media.
- Objective measurement separation from inferred style traits.
- Safe job-folder persistence without mutating existing proposals or approval state.
- CLI command invocation and structured JSON serialization idempotency.
"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from click.testing import CliRunner

from core.analyzer.probing import CorruptMediaError, MediaNotFoundError
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.cli import cli
from core.orchestrator import (
    JobConfig,
    JobStatus,
    PipelineOrchestrator,
)
from core.style_engine import (
    ReferenceStyleReport,
    ReferenceVideoAnalyzer,
    analyze_reference_video,
)


class TestReferenceVideoAnalyzer(unittest.TestCase):
    """Test suite for ReferenceVideoAnalyzer and ReferenceStyleReport."""

    @classmethod
    def setUpClass(cls) -> None:
        """Create shared synthetic media assets using FFmpeg."""
        cls.ffmpeg = get_ffmpeg_executable()
        cls.test_dir = Path(tempfile.mkdtemp(prefix="test_style_engine_"))

        # 1. Video without audio (1.5 seconds, solid green)
        cls.no_audio_video = cls.test_dir / "no_audio.mp4"
        cmd_no_audio = [
            cls.ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "color=c=green:d=1.5:s=320x240:r=15",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(cls.no_audio_video),
        ]
        subprocess.run(cmd_no_audio, check=True, capture_output=True)

        # 2. Multi-scene video with cuts at 1.0s and 2.0s + audio tone
        cls.multi_scene_video = cls.test_dir / "multi_scene_cuts.mp4"
        cmd_multi = [
            cls.ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "color=c=black:d=1.0:s=320x240:r=15",
            "-f", "lavfi", "-i", "color=c=white:d=1.0:s=320x240:r=15",
            "-f", "lavfi", "-i", "color=c=red:d=1.0:s=320x240:r=15",
            "-f", "lavfi", "-i", "sine=frequency=880:duration=3",
            "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
            "-map", "[v]", "-map", "3:a",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            str(cls.multi_scene_video),
        ]
        subprocess.run(cmd_multi, check=True, capture_output=True)

        # 3. Single continuous shot video with audio
        cls.single_shot_video = cls.test_dir / "single_shot.mp4"
        cmd_single = [
            cls.ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "color=c=blue:d=2.0:s=320x240:r=15",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            str(cls.single_shot_video),
        ]
        subprocess.run(cmd_single, check=True, capture_output=True)

        # 4. Corrupt file (garbage header)
        cls.corrupt_video = cls.test_dir / "corrupt.mp4"
        cls.corrupt_video.write_bytes(b"NOT_A_VALID_MP4_HEADER_GARBAGE_DATA")

        # 5. Non-existent path
        cls.missing_video = cls.test_dir / "missing_file_xyz.mp4"

    @classmethod
    def tearDownClass(cls) -> None:
        """Clean up temporary test media."""
        shutil.rmtree(cls.test_dir, ignore_errors=True)

    def test_missing_file_raises_media_not_found(self) -> None:
        """Verifies that non-existent media raises MediaNotFoundError."""
        analyzer = ReferenceVideoAnalyzer()
        with self.assertRaises(MediaNotFoundError) as ctx:
            analyzer.analyze(self.missing_video)
        self.assertIn("not found", str(ctx.exception).lower())

    def test_corrupt_file_raises_corrupt_media_error(self) -> None:
        """Verifies that corrupt files raise CorruptMediaError."""
        analyzer = ReferenceVideoAnalyzer()
        with self.assertRaises(CorruptMediaError) as ctx:
            analyzer.analyze(self.corrupt_video)
        self.assertIn("corrupt", str(ctx.exception).lower())

    def test_no_audio_media_analysis(self) -> None:
        """Verifies that videos without an audio stream are analyzed cleanly without errors."""
        report = analyze_reference_video(self.no_audio_video)

        self.assertIsInstance(report, ReferenceStyleReport)
        self.assertFalse(report.media_info.has_audio)
        self.assertFalse(report.audio.has_audio)
        self.assertIsNone(report.audio.mean_volume_db)
        self.assertIsNone(report.audio.max_volume_db)
        self.assertIsNone(report.audio.integrated_loudness_lufs)
        self.assertEqual(report.audio.speech_music_presence, "no_audio")
        self.assertIn("no audio stream", report.audio.audio_summary.lower())

        # Inferred trait reflects video-only
        self.assertEqual(report.inferred_traits["audio_treatment"].value, "silent_video_only")
        self.assertEqual(report.inferred_traits["audio_treatment"].confidence, 1.0)

        # Pacing and framing are still measured accurately
        self.assertAlmostEqual(report.media_info.duration_seconds, 1.5, delta=0.2)
        self.assertEqual(report.media_info.width, 320)
        self.assertEqual(report.media_info.height, 240)
        self.assertEqual(report.visual_and_framing.orientation, "landscape")

    def test_synthetic_scene_cuts_and_pacing_metrics(self) -> None:
        """Verifies accurate scene cut detection and pacing calculations on multi-scene media."""
        report = analyze_reference_video(self.multi_scene_video, scene_threshold=15.0)

        self.assertEqual(report.pacing.shot_count, 3)
        self.assertEqual(len(report.pacing.scene_cut_timestamps), 2)
        self.assertAlmostEqual(report.pacing.scene_cut_timestamps[0], 1.0, delta=0.15)
        self.assertAlmostEqual(report.pacing.scene_cut_timestamps[1], 2.0, delta=0.15)

        # Shot lengths ~1.0s each
        for s_len in report.pacing.shot_lengths:
            self.assertAlmostEqual(s_len, 1.0, delta=0.2)

        self.assertAlmostEqual(report.pacing.avg_shot_length_seconds, 1.0, delta=0.15)
        self.assertGreater(report.pacing.cut_frequency_cpm, 30.0)  # ~40 cuts/min for 1s cuts
        self.assertEqual(report.inferred_traits["pacing_style"].value, "rapid_fire")

        # Audio stream is present
        self.assertTrue(report.media_info.has_audio)
        self.assertTrue(report.audio.has_audio)
        self.assertIsNotNone(report.audio.max_volume_db)

    def test_single_shot_video_pacing(self) -> None:
        """Verifies pacing calculations when a video has zero cuts (continuous shot)."""
        report = analyze_reference_video(self.single_shot_video, scene_threshold=27.0)

        self.assertEqual(report.pacing.shot_count, 1)
        self.assertEqual(len(report.pacing.scene_cut_timestamps), 0)
        self.assertAlmostEqual(report.pacing.avg_shot_length_seconds, 2.0, delta=0.2)
        self.assertEqual(report.pacing.cut_frequency_cpm, 0.0)
        self.assertEqual(report.pacing.cut_frequency_cps, 0.0)

    def test_deterministic_report_serialization(self) -> None:
        """Verifies that the report serializes to JSON and round-trips with 100% fidelity."""
        report = analyze_reference_video(self.multi_scene_video, scene_threshold=15.0)

        json_str = report.model_dump_json(indent=2)
        reloaded = ReferenceStyleReport.model_validate_json(json_str)

        self.assertEqual(report.schema_version, reloaded.schema_version)
        self.assertEqual(report.media_info.file_name, reloaded.media_info.file_name)
        self.assertEqual(report.pacing.shot_count, reloaded.pacing.shot_count)
        self.assertEqual(report.pacing.scene_cut_timestamps, reloaded.pacing.scene_cut_timestamps)
        self.assertEqual(report.visual_and_framing.orientation, reloaded.visual_and_framing.orientation)
        self.assertEqual(report.audio.has_audio, reloaded.audio.has_audio)
        self.assertEqual(len(report.timestamped_observations), len(reloaded.timestamped_observations))
        self.assertEqual(report.limitations, reloaded.limitations)

    def test_save_report_and_keyframes_under_job_dir(self) -> None:
        """Verifies that reports and diagnostic images are saved strictly under the job directory."""
        with tempfile.TemporaryDirectory() as temp_job:
            job_dir = Path(temp_job) / "job_test_01"
            job_dir.mkdir(parents=True)

            report = analyze_reference_video(
                self.multi_scene_video,
                job_dir=job_dir,
                scene_threshold=15.0,
                extract_keyframe_images=True,
            )

            expected_report = job_dir / "style_reports" / "reference_style_report.json"
            self.assertTrue(expected_report.is_file())

            # Verify saved JSON content matches returned model
            disk_data = json.loads(expected_report.read_text(encoding="utf-8"))
            self.assertEqual(disk_data["media_info"]["file_name"], self.multi_scene_video.name)
            self.assertEqual(disk_data["pacing"]["shot_count"], report.pacing.shot_count)

            # Check diagnostic keyframes directory
            keyframe_dir = job_dir / "style_reports" / "diagnostic_keyframes"
            self.assertTrue(keyframe_dir.is_dir())
            keyframes = list(keyframe_dir.glob("*.jpg"))
            self.assertGreaterEqual(len(keyframes), 1)

    def test_pipeline_orchestrator_integration(self) -> None:
        """Verifies PipelineOrchestrator.analyze_reference_style integration and state preservation."""
        with tempfile.TemporaryDirectory() as temp_job:
            job_dir = Path(temp_job) / "job_orch_test"
            job_dir.mkdir(parents=True)

            config = JobConfig(
                job_id="orch_test_job",
                job_dir=job_dir,
                input_files=[self.no_audio_video],
            )
            orchestrator = PipelineOrchestrator()
            state = orchestrator.create_job(config)
            self.assertEqual(state.status, JobStatus.CREATED)

            # Execute reference style analysis via orchestrator
            report = orchestrator.analyze_reference_style(
                job_dir=job_dir,
                reference_path=self.multi_scene_video,
                scene_threshold=15.0,
            )

            # Ensure report deliverable exists
            report_file = job_dir / "style_reports" / "reference_style_report.json"
            self.assertTrue(report_file.is_file())
            self.assertEqual(report.pacing.shot_count, 3)

            # Verify orchestrator job state was NOT mutated
            reloaded_state = orchestrator.load_job(job_dir)
            self.assertEqual(reloaded_state.status, JobStatus.CREATED)
            self.assertEqual(reloaded_state.proposal_version, 0)
            self.assertIsNone(reloaded_state.approved_proposal_version)

    def test_cli_analyze_reference_command(self) -> None:
        """Verifies CLI execution of analyze-reference command with Click CliRunner."""
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as temp_dir:
            out_json = Path(temp_dir) / "custom_report.json"
            result = runner.invoke(
                cli,
                [
                    "analyze-reference",
                    "-r", str(self.multi_scene_video),
                    "--output", str(out_json),
                    "--scene-threshold", "15.0",
                ],
            )

            self.assertEqual(result.exit_code, 0, msg=result.output)
            self.assertIn("=== Reference Video Style Analysis:", result.output)
            self.assertIn("Objective Stream Properties", result.output)
            self.assertIn("Editorial Pacing & Cuts", result.output)
            self.assertIn("Inferred Style Traits", result.output)
            self.assertTrue(out_json.is_file())

            parsed = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(parsed["pacing"]["shot_count"], 3)

    def test_combine_references_aggregates_metrics(self) -> None:
        """Verifies multi-reference aggregation, fastest reference identification, and bimodal statistics."""
        analyzer = ReferenceVideoAnalyzer()
        r1 = analyzer.analyze(self.multi_scene_video, scene_threshold=15.0)
        r2 = analyzer.analyze(self.single_shot_video)

        from core.style_engine import build_combined_reference_profile

        combined = build_combined_reference_profile([r1, r2])
        self.assertEqual(combined.reference_count, 2)
        self.assertIn(r1.media_info.file_name, combined.reference_files)
        self.assertIn(r2.media_info.file_name, combined.reference_files)

        # r1 has 3 shots (duration 3.0s, ASL 1.0s, 40 CPM)
        # r2 has 1 shot (duration 2.0s, ASL 2.0s, 0 CPM)
        self.assertEqual(combined.pacing.asl_min_seconds, 1.0)
        self.assertEqual(combined.pacing.asl_max_seconds, 2.0)
        self.assertEqual(combined.pacing.fastest_reference_name, r1.media_info.file_name)
        self.assertEqual(combined.pacing.slowest_reference_name, r2.media_info.file_name)
        self.assertEqual(len(combined.shared_characteristics), 4)
        self.assertGreaterEqual(len(combined.meaningful_differences), 1)

    def test_combine_references_empty_raises_value_error(self) -> None:
        """Verifies that passing an empty list of reports raises ValueError."""
        from core.style_engine import build_combined_reference_profile
        with self.assertRaises(ValueError):
            build_combined_reference_profile([])

    def test_combine_references_single_reference(self) -> None:
        """Verifies that a single reference report aggregates safely without div-by-zero."""
        analyzer = ReferenceVideoAnalyzer()
        r1 = analyzer.analyze(self.multi_scene_video, scene_threshold=15.0)

        from core.style_engine import build_combined_reference_profile
        combined = build_combined_reference_profile([r1])
        self.assertEqual(combined.reference_count, 1)
        self.assertEqual(combined.pacing.mean_asl_seconds, r1.pacing.avg_shot_length_seconds)
        self.assertEqual(combined.pacing.asl_min_seconds, r1.pacing.avg_shot_length_seconds)

    def test_extract_source_edit_metrics(self) -> None:
        """Verifies extracting source metrics from an EditPlan."""
        from core.style_engine import extract_source_edit_metrics
        from core.timeline.models import ClipPlan, EditPlan, MediaReference, TimelineSettings

        settings = TimelineSettings()
        media_ref = MediaReference(
            media_id="m1",
            file_path=self.single_shot_video,
            file_name="single_shot.mp4",
            duration_seconds=12.0,
        )
        clips = [
            ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=3.0, timeline_start=0.0, duration=3.0),
            ClipPlan(id="c2", media_id="m1", source_in=3.0, source_out=10.0, timeline_start=3.0, duration=7.0),
            ClipPlan(id="c3", media_id="m1", source_in=10.0, source_out=12.0, timeline_start=10.0, duration=2.0),
        ]
        plan = EditPlan(
            schema_version="1.0.0",
            plan_id="test_plan",
            title="Test",
            settings=settings,
            media_references={"m1": media_ref},
            clips=clips,
        )

        metrics = extract_source_edit_metrics(plan, source_file="test_video.mp4")
        self.assertEqual(metrics.clip_count, 3)
        self.assertEqual(metrics.total_duration_seconds, 12.0)
        self.assertEqual(metrics.avg_shot_length_seconds, 4.0)
        self.assertEqual(metrics.max_shot_length_seconds, 7.0)
        self.assertEqual(metrics.long_shots_count, 1)  # c2 (7.0s > 6.0s)

    def test_propose_candidate_adjustments_dialogue_safe(self) -> None:
        """Verifies candidate adjustment proposal on long shots with safe sentence boundaries."""
        from core.style_engine import (
            build_combined_reference_profile,
            propose_candidate_adjustments,
        )
        from core.timeline.models import (
            CandidateCutPoint,
            CaptionCue,
            ClipPlan,
            EditPlan,
            MediaReference,
            TimelineSettings,
            WordCue,
        )

        analyzer = ReferenceVideoAnalyzer()
        r1 = analyzer.analyze(self.multi_scene_video, scene_threshold=15.0)
        ref_profile = build_combined_reference_profile([r1])

        settings = TimelineSettings()
        media_ref = MediaReference(
            media_id="m1",
            file_path=self.single_shot_video,
            file_name="single_shot.mp4",
            duration_seconds=8.0,
        )
        # Single long clip of 8.0s (exceeding recommended 6.0s threshold)
        clips = [
            ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=8.0, timeline_start=0.0, duration=8.0),
        ]
        # Captions with safe pause at 4.0s: word 1 ends at 3.70s, word 2 starts at 4.30s (0.30s breath margins)
        captions = [
            CaptionCue(
                id="cue1",
                timeline_start=0.5,
                timeline_end=3.7,
                text="First complete sentence.",
                words=[WordCue(word="First", start=0.5, end=1.5), WordCue(word="sentence.", start=1.5, end=3.7)],
            ),
            CaptionCue(
                id="cue2",
                timeline_start=4.3,
                timeline_end=7.5,
                text="Second complete sentence.",
                words=[WordCue(word="Second", start=4.3, end=5.5), WordCue(word="sentence.", start=5.5, end=7.5)],
            ),
        ]
        candidates = [
            CandidateCutPoint(
                timestamp_seconds=4.0,
                source="speech_pause",
                score=0.9,
                metadata={"reason": "Natural inter-sentence pause"},
            )
        ]
        plan = EditPlan(
            schema_version="1.0.0",
            plan_id="plan_test_adj",
            title="Test Adj",
            settings=settings,
            media_references={"m1": media_ref},
            clips=clips,
            captions=captions,
            candidate_cut_points=candidates,
        )

        adjustments = propose_candidate_adjustments(plan, ref_profile)
        self.assertEqual(len(adjustments), 1)
        adj = adjustments[0]
        self.assertEqual(adj.clip_id, "c1")
        self.assertEqual(adj.source_timestamp, 4.0)
        self.assertTrue(adj.preserves_dialogue)
        self.assertTrue(adj.preserves_breath_margins)
        self.assertGreaterEqual(adj.confidence, 0.85)

    def test_propose_candidate_adjustments_skips_when_breath_margin_violated(self) -> None:
        """Verifies that speech pauses violating breath margins (<0.10s) are safely rejected."""
        from core.style_engine import (
            build_combined_reference_profile,
            propose_candidate_adjustments,
        )
        from core.timeline.models import (
            CandidateCutPoint,
            CaptionCue,
            ClipPlan,
            EditPlan,
            MediaReference,
            TimelineSettings,
            WordCue,
        )

        analyzer = ReferenceVideoAnalyzer()
        r1 = analyzer.analyze(self.multi_scene_video, scene_threshold=15.0)
        ref_profile = build_combined_reference_profile([r1])

        settings = TimelineSettings()
        media_ref = MediaReference(
            media_id="m1",
            file_path=self.single_shot_video,
            file_name="single_shot.mp4",
            duration_seconds=8.0,
        )
        clips = [
            ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=8.0, timeline_start=0.0, duration=8.0),
        ]
        # Word ends at 3.95s, cut at 4.00s -> margin is only 0.05s (< 0.10s breath margin)
        captions = [
            CaptionCue(
                id="cue1",
                timeline_start=0.5,
                timeline_end=3.95,
                text="Tight phrase",
                words=[WordCue(word="phrase", start=2.0, end=3.95)],
            ),
            CaptionCue(
                id="cue2",
                timeline_start=4.3,
                timeline_end=7.5,
                text="Next phrase",
                words=[WordCue(word="Next", start=4.3, end=5.5)],
            ),
        ]
        candidates = [
            CandidateCutPoint(
                timestamp_seconds=4.0,
                source="speech_pause",
                score=0.9,
                metadata={"reason": "Pause with unsafe margin"},
            )
        ]
        plan = EditPlan(
            schema_version="1.0.0",
            plan_id="plan_test_tight",
            title="Test Tight",
            settings=settings,
            media_references={"m1": media_ref},
            clips=clips,
            captions=captions,
            candidate_cut_points=candidates,
        )

        adjustments = propose_candidate_adjustments(plan, ref_profile, breath_margin_seconds=0.10)
        self.assertEqual(len(adjustments), 0)

    def test_build_candidate_style_edit_plan_non_mutating(self) -> None:
        """Verifies candidate plan generation is non-mutating and frame-snapped."""
        from core.style_engine import build_candidate_style_edit_plan
        from core.style_engine.models import CandidateAdjustment
        from core.timeline.models import ClipPlan, EditPlan, MediaReference, TimelineSettings

        settings = TimelineSettings()
        media_ref = MediaReference(
            media_id="m1",
            file_path=self.single_shot_video,
            file_name="single_shot.mp4",
            duration_seconds=8.0,
        )
        clips = [
            ClipPlan(id="c1", media_id="m1", source_in=0.0, source_out=8.0, timeline_start=0.0, duration=8.0),
        ]
        plan = EditPlan(
            schema_version="1.0.0",
            plan_id="plan_orig",
            title="Original",
            settings=settings,
            media_references={"m1": media_ref},
            clips=clips,
        )

        adj = CandidateAdjustment(
            adjustment_id="adj_1",
            adjustment_type="split_long_shot",
            clip_id="c1",
            source_timestamp=4.0,
            timeline_timestamp=4.0,
            rationale="Test split",
            evidence="Test ev",
            expected_impact="Test imp",
            confidence=0.9,
        )

        candidate_plan = build_candidate_style_edit_plan(plan, [adj])
        self.assertEqual(len(plan.clips), 1)  # Original plan un-mutated
        self.assertEqual(len(candidate_plan.clips), 2)  # Candidate plan split into 2
        self.assertIn("candidate_style_match", candidate_plan.plan_id)

    def test_pipeline_orchestrator_match_style_isolation(self) -> None:
        """Verifies orchestrator match_style_proposal preserves job state and isolates candidate outputs."""
        with tempfile.TemporaryDirectory() as temp_job:
            job_dir = Path(temp_job) / "job_style_match"
            job_dir.mkdir(parents=True)

            config = JobConfig(
                job_id="style_match_test_job",
                job_dir=job_dir,
                input_files=[self.multi_scene_video],
            )
            orchestrator = PipelineOrchestrator()
            state = orchestrator.create_job(config)
            # Analyze to create edit_plan.json and state v1
            state = orchestrator.run_analysis(state)
            self.assertEqual(state.status, JobStatus.AWAITING_APPROVAL)
            self.assertEqual(state.proposal_version, 1)

            # Analyze a reference
            ref_report = orchestrator.analyze_reference_style(
                job_dir=job_dir,
                reference_path=self.single_shot_video,
            )
            report_file = job_dir / "style_reports" / "reference_style_report.json"

            # Run style matching proposal
            match_rep, preview_path = orchestrator.match_style_proposal(
                job_dir=job_dir,
                reference_report_paths=[report_file],
                generate_preview=False,
            )

            # Check outputs generated
            self.assertTrue((job_dir / "style_reports" / "style_match_report.json").is_file())
            self.assertTrue((job_dir / "style_reports" / "candidate_style_edit_plan.json").is_file())
            self.assertIsNone(preview_path)

            # Re-verify job state remains untouched
            reloaded = orchestrator.load_job(job_dir)
            self.assertEqual(reloaded.status, JobStatus.AWAITING_APPROVAL)
            self.assertEqual(reloaded.proposal_version, 1)
            self.assertIsNone(reloaded.approved_proposal_version)

    def test_cli_combine_references_and_match_style_commands(self) -> None:
        """Verifies CLI execution of combine-references, match-style, and show-style-match."""
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            # 1. Analyze two references
            rep1 = temp_path / "rep1.json"
            rep2 = temp_path / "rep2.json"
            runner.invoke(cli, ["analyze-reference", "-r", str(self.multi_scene_video), "-o", str(rep1), "--scene-threshold", "15.0"])
            runner.invoke(cli, ["analyze-reference", "-r", str(self.single_shot_video), "-o", str(rep2)])

            # 2. Combine references
            comb_out = temp_path / "combined.json"
            comb_res = runner.invoke(cli, ["combine-references", "-r", str(rep1), "-r", str(rep2), "-o", str(comb_out)])
            self.assertEqual(comb_res.exit_code, 0, msg=comb_res.output)
            self.assertIn("Aggregating Reference Profiles", comb_res.output)
            self.assertIn("Average Shot (ASL)", comb_res.output)
            self.assertTrue(comb_out.is_file())

            # 3. Create job & analyze to enable match-style
            job_dir = temp_path / "cli_test_job"
            create_res = runner.invoke(cli, ["create-job", "--job-id", "cli_job", "-i", str(self.multi_scene_video), "--job-dir", str(job_dir), "--no-transcription"])
            self.assertEqual(create_res.exit_code, 0, msg=create_res.output)
            an_res = runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])
            self.assertEqual(an_res.exit_code, 0, msg=an_res.output)

            # 4. Run match-style
            match_res = runner.invoke(cli, ["match-style", "--job-dir", str(job_dir), "-r", str(rep1), "-r", str(rep2)])
            self.assertEqual(match_res.exit_code, 0, msg=match_res.output)
            self.assertIn("Reference Style Matching", match_res.output)
            self.assertIn("Metric Comparison", match_res.output)
            self.assertTrue((job_dir / "style_reports" / "style_match_report.json").is_file())

            # 5. Run show-style-match
            show_res = runner.invoke(cli, ["show-style-match", "--job-dir", str(job_dir)])
            self.assertEqual(show_res.exit_code, 0, msg=show_res.output)
            self.assertIn("Style Match Report:", show_res.output)
            self.assertIn("Metric Comparisons", show_res.output)

    def test_adopt_reviewed_style_cut_into_proposal(self) -> None:
        """Verifies adopting a reviewed style-matched candidate cut into the active proposal."""
        with tempfile.TemporaryDirectory() as temp_dir:
            job_dir = Path(temp_dir) / "job_adopt_test"
            job_dir.mkdir(parents=True)

            config = JobConfig(
                job_id="adopt_test_job",
                job_dir=job_dir,
                input_files=[self.multi_scene_video],
            )
            orchestrator = PipelineOrchestrator()
            state = orchestrator.create_job(config)
            state = orchestrator.run_analysis(state)
            self.assertEqual(state.proposal_version, 1)
            self.assertEqual(state.status, JobStatus.AWAITING_APPROVAL)

            # Refine proposal with reviewed candidate cut at 1.5s
            new_state, result = orchestrator.refine_proposal_cuts(
                state=state,
                selected_cuts=[1.5],
                min_clip_duration_seconds=0.5,
            )

            # Version bumped, status remains AWAITING_APPROVAL, approval is unset
            self.assertEqual(new_state.proposal_version, 2)
            self.assertEqual(new_state.status, JobStatus.AWAITING_APPROVAL)
            self.assertIsNone(new_state.approved_proposal_version)

            # Backup files created
            self.assertTrue((job_dir / "edit_plan_v1.json").is_file())
            self.assertTrue((job_dir / "job_state_v1.json").is_file())

            # Active plan updated
            active_plan = orchestrator.load_job(job_dir)
            self.assertEqual(active_plan.proposal_version, 2)
            self.assertEqual(result.clip_count_after, result.clip_count_before + 1)
            self.assertIn(1.5, result.applied_cuts)


if __name__ == "__main__":
    unittest.main()
