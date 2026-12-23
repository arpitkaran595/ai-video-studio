"""
tests.test_pipeline_orchestrator — Comprehensive Test Suite for Phase 4.1 Orchestrator & Approval Gate

Tests the pipeline orchestrator, explicit job state transitions, mandatory user approval
gates, review package generation, approval invalidation upon plan mutation, cancellation,
preview safeguards, export dispatch, and synthetic end-to-end workflow execution.
All artifacts are strictly isolated in jobs/test_phase4_1/.
"""

import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from core.analyzer.models import SegmentInfo, TranscriptionResult, WordInfo
from core.analyzer.probing import MediaNotFoundError, get_ffprobe_executable, probe_media
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.exporters.ffmpeg_builder import RenderOutputExistsError, UnsupportedFeatureError
from core.orchestrator import (
    ApprovalRequiredError,
    ExportDispatcher,
    ExportResult,
    ExportTarget,
    InvalidStateTransitionError,
    JobConfig,
    JobState,
    JobStatus,
    PipelineOrchestrator,
    load_job_state,
    save_job_state,
)
from core.orchestrator.state_machine import transition_state
from core.timeline.manifest import load_edit_plan_manifest
from core.timeline.models import ClipPlan, EditPlan, Resolution, TimelineSettings


class TestPipelineOrchestrator(unittest.TestCase):
    """Test suite for PipelineOrchestrator, Approval Gate, and Export Dispatcher."""

    @classmethod
    def setUpClass(cls):
        cls.test_dir = Path("jobs/test_phase4_1").resolve()
        if cls.test_dir.exists():
            shutil.rmtree(cls.test_dir, ignore_errors=True)
        cls.test_dir.mkdir(parents=True, exist_ok=True)

        cls.ffmpeg = get_ffmpeg_executable()
        cls.ffprobe = get_ffprobe_executable()

        # Create two synthetic portrait clips for testing
        cls.clip_a = cls.test_dir / "synthetic_a.mp4"
        cls.clip_b = cls.test_dir / "synthetic_b.mp4"

        # Clip A: 1.0s, 1080x1920 portrait, 440 Hz audio
        subprocess.run(
            [
                cls.ffmpeg, "-y",
                "-f", "lavfi", "-i", "color=c=red:s=1080x1920:d=1.0:r=30",
                "-f", "lavfi", "-i", "sine=f=440:d=1.0:r=48000",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                str(cls.clip_a)
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Clip B: 1.5s, 1080x1920 portrait, 880 Hz audio
        subprocess.run(
            [
                cls.ffmpeg, "-y",
                "-f", "lavfi", "-i", "color=c=blue:s=1080x1920:d=1.5:r=30",
                "-f", "lavfi", "-i", "sine=f=880:d=1.5:r=48000",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                str(cls.clip_b)
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        cls.orchestrator = PipelineOrchestrator(base_jobs_dir=cls.test_dir)

    def test_01_job_creation_and_file_validation(self):
        """Test creating a job with valid and missing input files."""
        job_dir = self.test_dir / "job_01"
        config = JobConfig(
            job_id="job_01",
            job_dir=job_dir,
            input_files=[self.clip_a, self.clip_b],
        )

        state = self.orchestrator.create_job(config)
        self.assertEqual(state.job_id, "job_01")
        self.assertEqual(state.status, JobStatus.CREATED)
        self.assertEqual(state.proposal_version, 0)
        self.assertIsNone(state.approved_proposal_version)

        # State file must exist on disk
        state_file = job_dir / "job_state.json"
        self.assertTrue(state_file.is_file())

        # Test missing media error on non-existent input
        bad_config = JobConfig(
            job_id="job_bad",
            job_dir=self.test_dir / "job_bad",
            input_files=[Path("non_existent_file.mp4")],
        )
        with self.assertRaises(MediaNotFoundError):
            self.orchestrator.create_job(bad_config)

    def test_02_job_persistence_and_reload(self):
        """Test serializing JobState and reloading it from disk."""
        job_dir = self.test_dir / "job_02"
        config = JobConfig(
            job_id="job_02",
            job_dir=job_dir,
            input_files=[self.clip_a],
        )
        original_state = self.orchestrator.create_job(config)
        reloaded = self.orchestrator.load_job(job_dir)

        self.assertEqual(reloaded.job_id, original_state.job_id)
        self.assertEqual(reloaded.status, original_state.status)
        self.assertEqual(reloaded.created_at, original_state.created_at)

    def test_03_invalid_state_transitions(self):
        """Test that illegal lifecycle jumps raise InvalidStateTransitionError."""
        job_dir = self.test_dir / "job_03"
        config = JobConfig(
            job_id="job_03",
            job_dir=job_dir,
            input_files=[self.clip_a],
        )
        state = self.orchestrator.create_job(config)
        self.assertEqual(state.status, JobStatus.CREATED)

        # Cannot jump from CREATED directly to APPROVED
        with self.assertRaises(InvalidStateTransitionError):
            self.orchestrator.approve_proposal(state, proposal_version=1)

        # Cannot jump from CREATED directly to COMPLETED
        with self.assertRaises(InvalidStateTransitionError):
            transition_state(state, JobStatus.COMPLETED)

        # Cannot export before approval
        with self.assertRaises(ApprovalRequiredError):
            self.orchestrator.execute_export(state, target=ExportTarget.FFMPEG)

    def test_04_analysis_synthesizes_proposal_and_review_package(self):
        """Test running analysis creates EditPlan, ReviewPackage, and waits for approval."""
        job_dir = self.test_dir / "job_04"
        config = JobConfig(
            job_id="job_04",
            job_dir=job_dir,
            input_files=[self.clip_a, self.clip_b],
            run_transcription=False,  # Skip Faster-Whisper model load for this fast unit test
            run_scene_detection=False,
        )
        state = self.orchestrator.create_job(config)
        analyzed_state = self.orchestrator.run_analysis(state)

        # Status must be strictly AWAITING_APPROVAL
        self.assertEqual(analyzed_state.status, JobStatus.AWAITING_APPROVAL)
        self.assertEqual(analyzed_state.proposal_version, 1)
        self.assertIsNone(analyzed_state.approved_proposal_version)

        # ReviewPackage checks
        pkg = analyzed_state.review_package
        self.assertIsNotNone(pkg)
        self.assertEqual(pkg.proposal_version, 1)
        self.assertEqual(pkg.clip_count, 2)
        self.assertAlmostEqual(pkg.total_duration_seconds, 2.5, places=1)
        self.assertEqual(pkg.resolution.width, 1080)
        self.assertEqual(pkg.resolution.height, 1920)
        self.assertEqual(pkg.aspect_ratio, "9:16")
        self.assertIn("Notice:", pkg.capabilities_notice)

        # Manifest must exist and be loadable
        self.assertTrue(analyzed_state.edit_plan_path.is_file())
        plan = load_edit_plan_manifest(analyzed_state.edit_plan_path)
        self.assertEqual(len(plan.clips), 2)

    def test_05_approval_tied_to_exact_proposal_version(self):
        """Test approving valid vs mismatched proposal version."""
        job_dir = self.test_dir / "job_05"
        config = JobConfig(
            job_id="job_05",
            job_dir=job_dir,
            input_files=[self.clip_a],
            run_transcription=False,
            run_scene_detection=False,
        )
        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)
        self.assertEqual(state.proposal_version, 1)

        # Attempt to approve wrong version (version 2 when proposal is at version 1)
        with self.assertRaises(ApprovalRequiredError):
            self.orchestrator.approve_proposal(state, proposal_version=2)

        # Approve matching version 1
        approved_state = self.orchestrator.approve_proposal(state, proposal_version=1, approved_by="editor_alice")
        self.assertEqual(approved_state.status, JobStatus.APPROVED)
        self.assertEqual(approved_state.approved_proposal_version, 1)
        self.assertEqual(approved_state.approved_by, "editor_alice")
        self.assertIsNotNone(approved_state.approved_at)

    def test_06_proposal_update_invalidates_previous_approval(self):
        """Test that updating an approved proposal invalidates approval and forces re-review."""
        job_dir = self.test_dir / "job_06"
        config = JobConfig(
            job_id="job_06",
            job_dir=job_dir,
            input_files=[self.clip_a],
            run_transcription=False,
            run_scene_detection=False,
        )
        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)
        approved_state = self.orchestrator.approve_proposal(state, proposal_version=1)
        self.assertEqual(approved_state.status, JobStatus.APPROVED)

        # Modify edit plan (e.g. adjust clip in/out)
        plan = load_edit_plan_manifest(approved_state.edit_plan_path)
        modified_clips = [
            plan.clips[0].model_copy(update={"source_out": 0.8, "duration": 0.8})
        ]
        modified_plan = plan.model_copy(update={"clips": modified_clips})

        # Update proposal
        updated_state = self.orchestrator.update_proposal(approved_state, modified_plan)

        # CRITICAL SAFETY CHECKS:
        # Status reverted to AWAITING_APPROVAL
        self.assertEqual(updated_state.status, JobStatus.AWAITING_APPROVAL)
        # Version incremented to 2
        self.assertEqual(updated_state.proposal_version, 2)
        # Prior approval wiped out
        self.assertIsNone(updated_state.approved_proposal_version)
        self.assertIsNone(updated_state.approved_at)
        self.assertIsNone(updated_state.approved_by)

        # Export must be blocked because approval is invalidated
        with self.assertRaises(ApprovalRequiredError):
            self.orchestrator.execute_export(updated_state, target=ExportTarget.FFMPEG)

        # Approving version 1 must now fail (current version is 2)
        with self.assertRaises(ApprovalRequiredError):
            self.orchestrator.approve_proposal(updated_state, proposal_version=1)

        # Approving version 2 succeeds
        reapproved_state = self.orchestrator.approve_proposal(updated_state, proposal_version=2)
        self.assertEqual(reapproved_state.status, JobStatus.APPROVED)
        self.assertEqual(reapproved_state.approved_proposal_version, 2)

    def test_07_preview_render_does_not_approve_job(self):
        """Test that generating previews never triggers implicit approval."""
        job_dir = self.test_dir / "job_07"
        config = JobConfig(
            job_id="job_07",
            job_dir=job_dir,
            input_files=[self.clip_a],
            run_transcription=False,
            run_scene_detection=False,
        )
        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)
        self.assertEqual(state.status, JobStatus.AWAITING_APPROVAL)

        # Render Remotion preview manifest
        preview_manifest = self.orchestrator.render_preview(state, preview_type="remotion")
        self.assertTrue(preview_manifest.is_file())

        # Status must remain strictly AWAITING_APPROVAL
        reloaded = self.orchestrator.load_job(job_dir)
        self.assertEqual(reloaded.status, JobStatus.AWAITING_APPROVAL)
        self.assertIsNone(reloaded.approved_proposal_version)

    def test_08_rejection_and_cancellation_handling(self):
        """Test explicit reject and cancel transitions."""
        job_dir = self.test_dir / "job_08"
        config = JobConfig(
            job_id="job_08",
            job_dir=job_dir,
            input_files=[self.clip_a],
            run_transcription=False,
            run_scene_detection=False,
        )
        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)

        # Reject proposal
        rejected_state = self.orchestrator.reject_proposal(state, reason="Pacing too fast")
        self.assertEqual(rejected_state.status, JobStatus.REJECTED)
        self.assertEqual(rejected_state.rejection_reason, "Pacing too fast")

        # Cancel job from rejected
        cancelled_state = self.orchestrator.cancel_job(rejected_state, reason="Client abandoned project")
        self.assertEqual(cancelled_state.status, JobStatus.CANCELLED)
        self.assertEqual(cancelled_state.cancellation_reason, "Client abandoned project")

        # Terminal state cannot be transitioned
        with self.assertRaises(InvalidStateTransitionError):
            self.orchestrator.approve_proposal(cancelled_state, proposal_version=1)

    def test_09_export_dispatcher_and_overwrite_protection(self):
        """Test multi-target dispatching and output existence guard."""
        job_dir = self.test_dir / "job_09"
        config = JobConfig(
            job_id="job_09",
            job_dir=job_dir,
            input_files=[self.clip_a],
            run_transcription=False,
            run_scene_detection=False,
        )
        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)
        state = self.orchestrator.approve_proposal(state, proposal_version=1)

        # Dispatch FCP7 XML
        xml_out = job_dir / "test_seq.xml"
        res_xml = ExportDispatcher.dispatch(
            plan=load_edit_plan_manifest(state.edit_plan_path),
            target=ExportTarget.FCP7_XML,
            output_path=xml_out,
            overwrite=False,
        )
        self.assertTrue(res_xml.output_path.is_file())

        # Second dispatch without overwrite must raise RenderOutputExistsError
        with self.assertRaises(RenderOutputExistsError):
            ExportDispatcher.dispatch(
                plan=load_edit_plan_manifest(state.edit_plan_path),
                target=ExportTarget.FCP7_XML,
                output_path=xml_out,
                overwrite=False,
            )

        # With overwrite=True, succeeds
        res_overwrite = ExportDispatcher.dispatch(
            plan=load_edit_plan_manifest(state.edit_plan_path),
            target=ExportTarget.FCP7_XML,
            output_path=xml_out,
            overwrite=True,
        )
        self.assertTrue(res_overwrite.output_path.is_file())

    def test_10_end_to_end_synthetic_flow(self):
        """
        Full end-to-end synthetic verification:
        create_job → run_analysis → proposal review → approval gate → execute_export → MP4 verification
        """
        job_dir = self.test_dir / "job_10_e2e"
        config = JobConfig(
            job_id="job_10_e2e",
            job_dir=job_dir,
            input_files=[self.clip_a, self.clip_b],
            generate_proxies=True,
            run_transcription=False,
            run_scene_detection=False,
            target_resolution=Resolution(width=1080, height=1920),
            target_fps=30.0,
        )

        # 1. Create Job
        state = self.orchestrator.create_job(config)
        self.assertEqual(state.status, JobStatus.CREATED)

        # 2. Run Analysis
        state = self.orchestrator.run_analysis(state)
        self.assertEqual(state.status, JobStatus.AWAITING_APPROVAL)
        self.assertEqual(state.proposal_version, 1)
        self.assertEqual(len(state.proxy_paths), 2)

        # Verify proxy files exist
        for proxy_path in state.proxy_paths.values():
            self.assertTrue(proxy_path.is_file())

        # Verify Review Package
        self.assertEqual(state.review_package.clip_count, 2)
        self.assertAlmostEqual(state.review_package.total_duration_seconds, 2.5, places=1)

        # 3. Verify Final Render Blocked Before Approval
        with self.assertRaises(ApprovalRequiredError):
            self.orchestrator.execute_export(state, target=ExportTarget.FFMPEG)

        # 4. Explicit User Approval
        state = self.orchestrator.approve_proposal(state, proposal_version=1, approved_by="lead_director")
        self.assertEqual(state.status, JobStatus.APPROVED)

        # 5. Execute Export
        final_mp4 = job_dir / "final_assembly.mp4"
        completed_state = self.orchestrator.execute_export(
            state=state,
            target=ExportTarget.FFMPEG,
            output_path=final_mp4,
            overwrite=True,
        )
        self.assertEqual(completed_state.status, JobStatus.COMPLETED)
        self.assertIn("ffmpeg", completed_state.export_artifacts)
        self.assertTrue(final_mp4.is_file())

        # 6. Physical Verification with FFprobe
        meta = probe_media(final_mp4)
        pv = meta.primary_video
        self.assertIsNotNone(pv)
        self.assertEqual(pv.width, 1080)
        self.assertEqual(pv.height, 1920)
        self.assertAlmostEqual(pv.fps, 30.0, places=1)
        self.assertAlmostEqual(meta.duration_seconds, 2.5, places=1)

        # 7. Bitstream Decode Validation
        decode_cmd = [self.ffmpeg, "-v", "error", "-i", str(final_mp4), "-f", "null", "-"]
        decode_run = subprocess.run(decode_cmd, capture_output=True, text=True)
        self.assertEqual(decode_run.returncode, 0)
        self.assertEqual(decode_run.stderr.strip(), "")

    @patch("core.orchestrator.engine.transcribe")
    def test_11_transcription_source_path_and_captions(self, mock_transcribe):
        """Verify transcribe is invoked with source_path keyword argument and captions are populated."""
        mock_transcribe.return_value = TranscriptionResult(
            source_path=self.clip_a,
            text="Hello world",
            language="en",
            duration_seconds=1.0,
            word_count=2,
            segments=[
                SegmentInfo(
                    id=0,
                    start=0.1,
                    end=0.9,
                    text="Hello world",
                    words=[
                        WordInfo(word="Hello", start=0.1, end=0.5, probability=0.99),
                        WordInfo(word="world", start=0.5, end=0.9, probability=0.98),
                    ],
                )
            ],
        )

        job_dir = self.test_dir / "job_11_transcribe"
        config = JobConfig(
            job_id="job_11_transcribe",
            job_dir=job_dir,
            input_files=[self.clip_a],
            generate_proxies=False,
            run_transcription=True,
            run_scene_detection=False,
        )

        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)

        # Verify transcribe was called with source_path keyword arg
        mock_transcribe.assert_called_once()
        _, kwargs = mock_transcribe.call_args
        self.assertIn("source_path", kwargs)
        self.assertEqual(kwargs["source_path"], self.clip_a)

        # Verify review package has captions
        self.assertIsNotNone(state.review_package)
        self.assertEqual(state.review_package.caption_count, 1)
        self.assertEqual(state.review_package.captions_summary[0].text, "Hello world")

    @patch("core.orchestrator.engine.transcribe")
    def test_12_transcription_error_surfaced_in_diagnostics(self, mock_transcribe):
        """Verify unexpected transcription failures are recorded in warnings rather than silently swallowed."""
        mock_transcribe.side_effect = RuntimeError("Simulated speech engine failure")

        job_dir = self.test_dir / "job_12_transcribe_err"
        config = JobConfig(
            job_id="job_12_transcribe_err",
            job_dir=job_dir,
            input_files=[self.clip_a],
            generate_proxies=False,
            run_transcription=True,
            run_scene_detection=False,
        )

        state = self.orchestrator.create_job(config)
        state = self.orchestrator.run_analysis(state)

        # State transitions to AWAITING_APPROVAL despite transcription warning
        self.assertEqual(state.status, JobStatus.AWAITING_APPROVAL)
        self.assertIsNotNone(state.review_package)
        self.assertEqual(state.review_package.caption_count, 0)

        # Diagnostic warning must be surfaced in ReviewPackage warnings
        warnings_str = " ".join(state.review_package.warnings)
        self.assertIn("Transcription error", warnings_str)
        self.assertIn("Simulated speech engine failure", warnings_str)

    @patch("core.orchestrator.engine.detect_scenes")
    def test_13_configurable_scene_threshold_and_default(self, mock_detect_scenes):
        """Verify scene detection uses default 27.0 when unconfigured, and custom threshold when specified."""
        mock_detect_scenes.return_value = [0.5]

        # Case 1: Default threshold (None -> 27.0)
        job_dir_default = self.test_dir / "job_13_default_thresh"
        config_default = JobConfig(
            job_id="job_13_default_thresh",
            job_dir=job_dir_default,
            input_files=[self.clip_a],
            generate_proxies=False,
            run_transcription=False,
            run_scene_detection=True,
            scene_threshold=None,
        )
        state_default = self.orchestrator.create_job(config_default)
        self.orchestrator.run_analysis(state_default)

        mock_detect_scenes.assert_called_with(self.clip_a, threshold=27.0)

        # Case 2: Configured threshold 15.0
        mock_detect_scenes.reset_mock()
        job_dir_custom = self.test_dir / "job_13_custom_thresh"
        config_custom = JobConfig(
            job_id="job_13_custom_thresh",
            job_dir=job_dir_custom,
            input_files=[self.clip_a],
            generate_proxies=False,
            run_transcription=False,
            run_scene_detection=True,
            scene_threshold=15.0,
        )
        state_custom = self.orchestrator.create_job(config_custom)
        analyzed_custom = self.orchestrator.run_analysis(state_custom)

        mock_detect_scenes.assert_called_with(self.clip_a, threshold=15.0)

        # Check candidate cut point metadata includes threshold
        cands = analyzed_custom.review_package.candidate_cuts_summary
        self.assertEqual(len(cands), 1)
        self.assertIn("threshold: 15.0", cands[0].reason)

        # Check notice in warnings about lower threshold
        warnings_str = " ".join(analyzed_custom.review_package.warnings)
        self.assertIn("Lower scene detection threshold (15.0) active", warnings_str)


if __name__ == "__main__":
    unittest.main()
