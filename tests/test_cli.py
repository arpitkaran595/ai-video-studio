"""
tests.test_cli — Automated Verification Suite for Local Studio CLI & Cut Synthesis Refinement

Tests all CLI commands (doctor, create-job, analyze, show-review, preview, approve,
export, status, reject, cancel), error handling, approval gate blocking, overwrite
protection, and frame-aligned cut-synthesis rationale.
All artifacts are strictly isolated under jobs/test_phase4_2/.
"""

import shutil
import subprocess
import unittest
from pathlib import Path

from click.testing import CliRunner

from core.analyzer.probing import get_ffprobe_executable, probe_media
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.cli import cli
from core.orchestrator import PipelineOrchestrator
from core.timeline.manifest import load_edit_plan_manifest


class TestStudioCLI(unittest.TestCase):
    """Test suite for AI Video Studio CLI commands and cut synthesis."""

    @classmethod
    def setUpClass(cls):
        cls.test_dir = Path("jobs/test_phase4_2").resolve()
        if cls.test_dir.exists():
            shutil.rmtree(cls.test_dir, ignore_errors=True)
        cls.test_dir.mkdir(parents=True, exist_ok=True)

        cls.ffmpeg = get_ffmpeg_executable()
        cls.ffprobe = get_ffprobe_executable()

        # Synthetic clip A: 1.0s, 1080x1920 portrait, 440Hz audio
        cls.clip_a = cls.test_dir / "synthetic_a.mp4"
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

        # Synthetic clip B: 1.5s, 1080x1920 portrait, 880Hz audio
        cls.clip_b = cls.test_dir / "synthetic_b.mp4"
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

        cls.runner = CliRunner()

    def test_01_doctor_command(self):
        """Test 'doctor' command reports environment, versions, and capabilities."""
        result = self.runner.invoke(cli, ["doctor"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Operating System", result.output)
        self.assertIn("Python Runtime", result.output)
        self.assertIn("FFmpeg", result.output)
        self.assertIn("Supported Export Engines", result.output)
        self.assertIn("ffmpeg", result.output)
        self.assertIn("fcp7_xml", result.output)
        self.assertIn("remotion", result.output)
        self.assertIn("Mandatory Approval Gate", result.output)

    def test_02_create_job_invalid_input(self):
        """Test 'create-job' fails with actionable error on missing input media."""
        bad_dir = self.test_dir / "bad_job"
        result = self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "bad_job",
                "--job-dir", str(bad_dir),
                "-i", "non_existent_file_xyz.mp4",
            ],
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("ERROR", result.output)
        self.assertIn("Input file not found", result.output)

    def test_03_create_job_and_status(self):
        """Test 'create-job' registers job and 'status' inspects state."""
        job_dir = self.test_dir / "job_03"
        res_create = self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_03",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "-i", str(self.clip_b),
            ],
        )
        self.assertEqual(res_create.exit_code, 0)
        self.assertIn("registered successfully", res_create.output)
        self.assertTrue((job_dir / "job_state.json").is_file())

        res_status = self.runner.invoke(cli, ["status", "--job-dir", str(job_dir)])
        self.assertEqual(res_status.exit_code, 0)
        self.assertIn("Status           : CREATED", res_status.output)
        self.assertIn("Proposal Version : 0", res_status.output)
        self.assertIn("Inputs (2)", res_status.output)

    def test_04_analyze_and_show_review(self):
        """Test 'analyze' synthesizes proposal and 'show-review' renders review package."""
        job_dir = self.test_dir / "job_04"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_04",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "-i", str(self.clip_b),
                "--no-transcription",  # fast unit test
                "--no-scene-detection",
            ],
        )

        res_analyze = self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])
        self.assertEqual(res_analyze.exit_code, 0)
        self.assertIn("Analysis complete", res_analyze.output)
        self.assertIn("AWAITING_APPROVAL", res_analyze.output)

        res_review = self.runner.invoke(cli, ["show-review", "--job-dir", str(job_dir), "--detailed"])
        self.assertEqual(res_review.exit_code, 0)
        self.assertIn("Editorial Review Package", res_review.output)
        self.assertIn("Total Duration   : 2.500 seconds (75 frames)", res_review.output)
        self.assertIn("Proposed Cuts (2 clips)", res_review.output)
        self.assertIn("Rationale:", res_review.output)
        self.assertIn("Notice: Automated reference-video style matching", res_review.output)
        self.assertIn("approve --job-dir", res_review.output)

    def test_05_export_blocked_before_approval(self):
        """Test 'export' command is strictly blocked before explicit approval."""
        job_dir = self.test_dir / "job_05"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_05",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Attempt to export while in AWAITING_APPROVAL
        res_export = self.runner.invoke(
            cli,
            ["export", "--job-dir", str(job_dir), "--target", "ffmpeg"],
        )
        self.assertNotEqual(res_export.exit_code, 0)
        self.assertIn("GATE BLOCKED", res_export.output)
        self.assertIn("Mandatory user approval is required", res_export.output)

    def test_06_approval_version_mismatch(self):
        """Test 'approve' command rejects outdated or mismatched proposal versions."""
        job_dir = self.test_dir / "job_06"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_06",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Current proposal is version 1. Try approving version 2.
        res_approve = self.runner.invoke(
            cli,
            ["approve", "--job-dir", str(job_dir), "--version", "2", "-y"],
        )
        self.assertNotEqual(res_approve.exit_code, 0)
        self.assertIn("Approval version mismatch", res_approve.output)

    def test_07_preview_does_not_approve(self):
        """Test 'preview' produces preview artifact without altering approval status."""
        job_dir = self.test_dir / "job_07"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_07",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        res_preview = self.runner.invoke(
            cli,
            ["preview", "--job-dir", str(job_dir), "--type", "remotion"],
        )
        self.assertEqual(res_preview.exit_code, 0)
        self.assertIn("Preview generated successfully", res_preview.output)
        self.assertIn("Preview generation is NOT an approval", res_preview.output)

        # Check status remains AWAITING_APPROVAL
        res_status = self.runner.invoke(cli, ["status", "--job-dir", str(job_dir)])
        self.assertIn("Status           : AWAITING_APPROVAL", res_status.output)
        self.assertIn("Approved Version : None", res_status.output)

    def test_08_approved_export_and_overwrite_protection(self):
        """Test approval authorization, successful export, and destination overwrite protection."""
        job_dir = self.test_dir / "job_08"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_08",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "-i", str(self.clip_b),
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Approve version 1
        res_approve = self.runner.invoke(
            cli,
            ["approve", "--job-dir", str(job_dir), "--version", "1", "--by", "lead_editor", "-y"],
        )
        self.assertEqual(res_approve.exit_code, 0)
        self.assertIn("APPROVED by 'lead_editor'", res_approve.output)

        # Pre-create output file to test overwrite protection on APPROVED job
        out_mp4 = job_dir / "output_test.mp4"
        out_mp4.write_text("existing dummy content", encoding="utf-8")

        # First export without overwrite must be blocked with COLLISION
        res_export1 = self.runner.invoke(
            cli,
            ["export", "--job-dir", str(job_dir), "--target", "ffmpeg", "--output", str(out_mp4)],
        )
        self.assertNotEqual(res_export1.exit_code, 0)
        self.assertIn("COLLISION", res_export1.output)
        self.assertIn("already exists", res_export1.output)

        # Second export with --overwrite succeeds
        res_export2 = self.runner.invoke(
            cli,
            ["export", "--job-dir", str(job_dir), "--target", "ffmpeg", "--output", str(out_mp4), "--overwrite"],
        )
        self.assertEqual(res_export2.exit_code, 0)
        self.assertIn("Export completed successfully", res_export2.output)
        self.assertTrue(out_mp4.is_file())

        # Third export on already COMPLETED job must be blocked by approval gate
        res_export3 = self.runner.invoke(
            cli,
            ["export", "--job-dir", str(job_dir), "--target", "ffmpeg", "--output", str(out_mp4), "--overwrite"],
        )
        self.assertNotEqual(res_export3.exit_code, 0)
        self.assertIn("GATE BLOCKED", res_export3.output)

    def test_09_rejection_and_cancellation(self):
        """Test 'reject' and 'cancel' CLI commands."""
        job_dir = self.test_dir / "job_09"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_09",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Reject
        res_reject = self.runner.invoke(
            cli,
            ["reject", "--job-dir", str(job_dir), "--reason", "Cuts do not fit music cadence"],
        )
        self.assertEqual(res_reject.exit_code, 0)
        self.assertIn("proposal was REJECTED", res_reject.output)

        # Cancel
        res_cancel = self.runner.invoke(
            cli,
            ["cancel", "--job-dir", str(job_dir), "--reason", "Project discontinued"],
        )
        self.assertEqual(res_cancel.exit_code, 0)
        self.assertIn("has been CANCELLED", res_cancel.output)

        # Status check
        res_status = self.runner.invoke(cli, ["status", "--job-dir", str(job_dir)])
        self.assertIn("Status           : CANCELLED", res_status.output)
        self.assertIn("Cancel Reason    : Project discontinued", res_status.output)

    def test_10_cut_synthesis_frame_alignment_and_rationale(self):
        """Verify that cut synthesis produces integer frame-aligned timings and clear rationale."""
        job_dir = self.test_dir / "job_10"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_10",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "-i", str(self.clip_b),
                "--fps", "30.0",
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Load synthesized plan
        plan = load_edit_plan_manifest(job_dir / "edit_plan.json")
        fps = plan.settings.fps

        for clip in plan.clips:
            # Check frame alignment: duration * fps must be integer
            dur_frames = clip.duration * fps
            self.assertAlmostEqual(dur_frames, round(dur_frames), delta=0.0001)

            # Timeline start * fps must be integer
            start_frames = clip.timeline_start * fps
            self.assertAlmostEqual(start_frames, round(start_frames), delta=0.0001)

            # Rationale must be present and explain frame alignment
            self.assertIsNotNone(clip.rationale)
            self.assertIn("frame-aligned", clip.rationale)

        # Candidate cuts must include inter-clip boundary
        boundary_candidates = [c for c in plan.candidate_cut_points if c.source == "clip_boundary"]
        self.assertEqual(len(boundary_candidates), 1)
        self.assertIn("Sequential boundary cut transition", boundary_candidates[0].metadata["reason"])

    def test_11_cli_configurable_scene_threshold(self):
        """Verify create-job accepts --scene-threshold and records it in JobConfig."""
        job_dir = self.test_dir / "job_11_thresh"
        res = self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_11_thresh",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_a),
                "--scene-threshold", "15.0",
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.assertEqual(res.exit_code, 0)
        self.assertIn("Scene Thresh: 15.0", res.output)

        state = PipelineOrchestrator().load_job(job_dir)
        self.assertEqual(state.config.scene_threshold, 15.0)

    def test_12_cli_refine_cuts_and_preview(self):
        """Verify 'refine-cuts' command increments version, creates backups, and preview succeeds."""
        job_dir = self.test_dir / "job_12_refine"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_12_refine",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_b),  # 1.5s clip
                "--fps", "30.0",
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Split 1.5s clip at 0.7s (resulting in 2 clips: 0-0.7s and 0.7-1.5s)
        res_refine = self.runner.invoke(
            cli,
            [
                "refine-cuts",
                "--job-dir", str(job_dir),
                "--cut", "0.7",
            ],
        )
        self.assertEqual(res_refine.exit_code, 0)
        self.assertIn("Proposal refined successfully", res_refine.output)
        self.assertIn("Proposal Version    : v2", res_refine.output)
        self.assertIn("Clips Before / After: 1 -> 2", res_refine.output)

        # Check backups exist
        self.assertTrue((job_dir / "edit_plan_v1.json").is_file())
        self.assertTrue((job_dir / "job_state_v1.json").is_file())

        # Render preview with ffmpeg
        res_preview = self.runner.invoke(
            cli,
            [
                "preview",
                "--job-dir", str(job_dir),
                "--type", "ffmpeg",
                "--overwrite",
            ],
        )
        self.assertEqual(res_preview.exit_code, 0)
        self.assertIn("Preview generated successfully", res_preview.output)
        self.assertIn("preview_ffmpeg.mp4", res_preview.output)

    def test_13_cli_refine_cuts_trim_pauses(self):
        """Verify 'refine-cuts --trim-pauses' command executes dialogue tightening via CLI."""
        job_dir = self.test_dir / "job_13_tighten"
        self.runner.invoke(
            cli,
            [
                "create-job",
                "--job-id", "job_13_tighten",
                "--job-dir", str(job_dir),
                "-i", str(self.clip_b),  # 1.5s clip
                "--fps", "30.0",
                "--no-transcription",
                "--no-scene-detection",
            ],
        )
        self.runner.invoke(cli, ["analyze", "--job-dir", str(job_dir)])

        # Run refine-cuts with --trim-pauses (clip has no speech captions, so returns safely)
        res_refine = self.runner.invoke(
            cli,
            [
                "refine-cuts",
                "--job-dir", str(job_dir),
                "--trim-pauses",
                "--breath-margin", "0.10",
                "--min-pause", "0.30",
            ],
        )
        self.assertEqual(res_refine.exit_code, 0)
        self.assertIn("Proposal refined successfully", res_refine.output)
        self.assertIn("Notice: No dialogue captions or clips found to tighten", res_refine.output)


if __name__ == "__main__":
    unittest.main()
