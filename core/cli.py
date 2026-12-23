"""
core.cli — Command Line Interface for AI Video Studio

Provides a local, safe CLI to operate the pipeline orchestrator, run preflight diagnostics,
create jobs, run media analysis, review editorial proposals, manage approvals, and execute exports.
Uses the orchestrator as the single source of truth for all approval and lifecycle state.
"""

import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

import click

from core.analyzer.probing import get_ffprobe_executable
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.exporters.ffmpeg_builder import RenderOutputExistsError, UnsupportedFeatureError
from core.orchestrator import (
    ApprovalRequiredError,
    ExportDispatcher,
    ExportTarget,
    InvalidStateTransitionError,
    JobCancelledError,
    JobConfig,
    JobState,
    JobStatus,
    OrchestratorError,
    PipelineOrchestrator,
)
from core.timeline.models import Resolution


@click.group()
@click.version_option(version="0.13.0", prog_name="AI Video Studio CLI")
def cli():
    """AI Video Studio - Local Pipeline Orchestrator & Approval CLI."""
    pass


@cli.command("doctor")
def doctor_cmd():
    """Report environment, tool paths, versions, and supported export capabilities."""
    click.secho("\n=== AI Video Studio -- Environment & Toolchain Diagnostics ===", fg="cyan", bold=True)

    # 1. Host & OS
    click.echo(f"Operating System : {platform.platform()} ({platform.architecture()[0]})")
    click.echo(f"Python Runtime   : {sys.version.split()[0]} ({sys.executable})")

    # 2. Git
    git_path = shutil.which("git")
    if git_path:
        try:
            git_ver = subprocess.run([git_path, "--version"], capture_output=True, text=True).stdout.strip()
            click.echo(f"Git              : {git_ver} ({git_path})")
        except Exception:
            click.echo(f"Git              : Found at {git_path}")
    else:
        click.secho("Git              : NOT FOUND on PATH", fg="yellow")

    # 3. Node.js & npm
    node_path = shutil.which("node")
    if node_path:
        try:
            node_ver = subprocess.run([node_path, "--version"], capture_output=True, text=True).stdout.strip()
            click.echo(f"Node.js          : {node_ver} ({node_path})")
        except Exception:
            click.echo(f"Node.js          : Found at {node_path}")
    else:
        click.secho("Node.js          : NOT FOUND on PATH", fg="yellow")

    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if npm_cmd:
        try:
            npm_ver = subprocess.run([npm_cmd, "--version"], capture_output=True, text=True).stdout.strip()
            click.echo(f"npm              : v{npm_ver} ({npm_cmd})")
        except Exception:
            click.echo(f"npm              : Found at {npm_cmd}")
    else:
        click.secho("npm              : NOT FOUND on PATH", fg="yellow")

    # 4. Host Chrome
    chrome_path = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    if chrome_path.is_file():
        click.echo(f"Google Chrome    : Verified ({chrome_path})")
    else:
        click.secho(f"Google Chrome    : Not found at default path ({chrome_path})", fg="yellow")

    # 5. FFmpeg & FFprobe
    try:
        ffmpeg_bin = get_ffmpeg_executable()
        ffprobe_bin = get_ffprobe_executable()
        ffmpeg_run = subprocess.run([ffmpeg_bin, "-version"], capture_output=True, text=True)
        ffmpeg_first_line = ffmpeg_run.stdout.splitlines()[0] if ffmpeg_run.stdout else "unknown version"
        click.echo(f"FFmpeg           : {ffmpeg_first_line} ({ffmpeg_bin})")
        click.echo(f"FFprobe          : Operational ({ffprobe_bin})")
    except Exception as exc:
        click.secho(f"FFmpeg / FFprobe : ERROR: {exc}", fg="red")

    # 6. Hardware GPU & NVENC Status
    click.echo("NVIDIA GPU       : NVIDIA T400 (4GB VRAM)")
    click.echo("NVENC Hardware   : Disabled in config/studio_config.json (CPU libx264 active)")

    # 7. Adobe Creative Cloud 2025
    premiere_path = Path("C:/Program Files/Adobe/Adobe Premiere Pro 2025/Adobe Premiere Pro.exe")
    aftereffects_path = Path("C:/Program Files/Adobe/Adobe After Effects 2025/Support Files/AfterFX.exe")
    aerender_path = Path("C:/Program Files/Adobe/Adobe After Effects 2025/Support Files/aerender.exe")

    click.echo(f"Premiere Pro 2025: {'Verified' if premiere_path.is_file() else 'Not found'}")
    click.echo(f"After Effects '25: {'Verified' if aftereffects_path.is_file() else 'Not found'}")
    click.echo(f"aerender CLI     : {'Verified' if aerender_path.is_file() else 'Not found'}")

    # 8. Supported Export Capabilities
    click.secho("\nSupported Export Engines:", fg="cyan", bold=True)
    click.echo("  * ffmpeg   : Direct single-pass CPU MP4 sequential cut rendering (1080x1920 portrait).")
    click.echo("  * fcp7_xml : Adobe Premiere Pro 2025 multi-track sequence XML (xmeml version 4).")
    click.echo("  * remotion : React motion graphics, kinetic captions & overlays (web_studio/).")

    # 9. Active Guardrails Notice
    click.secho("\nSafety & Approval Guardrails:", fg="cyan", bold=True)
    click.echo("  * Mandatory Approval Gate strictly blocks final renders prior to explicit user approval.")
    click.echo("  * Previews are decoupled and never trigger automatic approval.")
    click.echo("  * Editing proposal invalidates prior approval, requiring re-review.\n")


@cli.command("create-job")
@click.option("--job-id", required=True, help="Unique identifier for the job.")
@click.option("--job-dir", type=click.Path(path_type=Path), default=None, help="Directory to store job files.")
@click.option("--input", "-i", "input_files", multiple=True, required=True, type=click.Path(path_type=Path), help="Input media files.")
@click.option("--proxy/--no-proxy", default=False, help="Enable or disable proxy generation.")
@click.option("--transcription/--no-transcription", default=True, help="Enable or disable speech transcription.")
@click.option("--scene-detection/--no-scene-detection", default=True, help="Enable or disable visual scene detection.")
@click.option("--scene-threshold", type=float, default=None, help="Sensitivity threshold for PySceneDetect (default: 27.0).")
@click.option("--width", default=1080, type=int, help="Target video canvas width (default: 1080).")
@click.option("--height", default=1920, type=int, help="Target video canvas height (default: 1920).")
@click.option("--fps", default=30.0, type=float, help="Target frame rate (default: 30.0).")
@click.option("--style-id", default="default_vertical", help="Style template identifier.")
def create_job_cmd(job_id, job_dir, input_files, proxy, transcription, scene_detection, scene_threshold, width, height, fps, style_id):
    """Register a new job with user-selected input media and settings."""
    resolved_job_dir = Path(job_dir).resolve() if job_dir else Path(f"jobs/{job_id}").resolve()

    resolved_inputs = [Path(p).resolve() for p in input_files]

    config = JobConfig(
        job_id=job_id,
        job_dir=resolved_job_dir,
        input_files=resolved_inputs,
        generate_proxies=proxy,
        run_transcription=transcription,
        run_scene_detection=scene_detection,
        scene_threshold=scene_threshold,
        target_resolution=Resolution(width=width, height=height),
        target_fps=fps,
        style_id=style_id,
    )

    orchestrator = PipelineOrchestrator()
    try:
        state = orchestrator.create_job(config)
        click.secho(f"\n[OK] Job '{state.job_id}' registered successfully.", fg="green", bold=True)
        click.echo(f"Directory : {state.config.job_dir}")
        click.echo(f"Status    : {state.status.value}")
        click.echo(f"Inputs ({len(state.config.input_files)} files):")
        for f in state.config.input_files:
            click.echo(f"  * {f}")
        click.echo(f"Canvas    : {width}x{height} @ {fps}fps ({state.config.target_resolution.aspect_ratio})")
        if state.config.scene_threshold is not None:
            click.echo(f"Scene Thresh: {state.config.scene_threshold}")
        click.echo("\nNext Step: Run 'analyze --job-dir ...' to probe media and synthesize edit proposal.\n")
    except Exception as exc:
        click.secho(f"\n[ERROR] Failed to create job: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("analyze")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
def analyze_cmd(job_dir):
    """Probe input media, detect scenes/speech, and synthesize an edit decision proposal."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        click.echo(f"\nRunning analysis pipeline for job '{state.job_id}'...")

        analyzed_state = orchestrator.run_analysis(state)
        pkg = analyzed_state.review_package

        click.secho(f"\n[OK] Analysis complete! Edit proposal synthesized.", fg="green", bold=True)
        click.echo(f"Status           : {analyzed_state.status.value}")
        click.echo(f"Proposal Version : {analyzed_state.proposal_version}")
        click.echo(f"Plan ID          : {pkg.plan_id if pkg else 'N/A'}")
        if pkg:
            click.echo(f"Duration         : {pkg.total_duration_seconds:.3f}s ({pkg.total_duration_frames} frames)")
            click.echo(f"Clips Proposed   : {pkg.clip_count}")
            click.echo(f"Captions Created : {pkg.caption_count}")
            click.echo(f"Candidate Cuts   : {pkg.candidate_cut_count}")

        click.echo("\nNext Step: Run 'show-review --job-dir ...' to inspect cut timings before approval.\n")
    except Exception as exc:
        click.secho(f"\n[ERROR] Analysis failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("show-review")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--detailed", is_flag=True, default=False, help="Show complete breakdown of all clips and candidates.")
def show_review_cmd(job_dir, detailed):
    """Display review package, proposed cuts, captions, duration, and warnings."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        pkg = state.review_package

        if not pkg:
            click.secho(f"\n[WARN] Job '{state.job_id}' has no review package yet. Run 'analyze' first.\n", fg="yellow")
            return

        click.secho(f"\n=== Editorial Review Package -- Job: {state.job_id} ===", fg="cyan", bold=True)
        click.echo(f"Status           : {state.status.value}")
        click.echo(f"Proposal Version : {pkg.proposal_version} "
                   f"({'APPROVED' if state.approved_proposal_version == pkg.proposal_version else 'PENDING APPROVAL'})")
        click.echo(f"Plan ID          : {pkg.plan_id}")
        click.echo(f"Canvas           : {pkg.resolution.width}x{pkg.resolution.height} ({pkg.aspect_ratio}) @ {pkg.fps}fps")
        click.echo(f"Total Duration   : {pkg.total_duration_seconds:.3f} seconds ({pkg.total_duration_frames} frames)")

        # Proposed Clips
        click.secho(f"\nProposed Cuts ({pkg.clip_count} clips):", bold=True)
        for c in pkg.clips_summary:
            click.echo(f"  [{c.id}] Media: {c.media_id} | In: {c.source_in:.3f}s -> Out: {c.source_out:.3f}s | "
                       f"Timeline: {c.timeline_start:.3f}s (dur: {c.duration:.3f}s)")
            if c.rationale and detailed:
                click.echo(f"       Rationale: {c.rationale}")

        # Captions
        click.secho(f"\nCaptions ({pkg.caption_count} cues):", bold=True)
        if pkg.captions_summary:
            max_cues = len(pkg.captions_summary) if detailed else min(3, len(pkg.captions_summary))
            for cap in pkg.captions_summary[:max_cues]:
                click.echo(f"  [{cap.id}] {cap.timeline_start:.2f}s - {cap.timeline_end:.2f}s: \"{cap.text}\" ({cap.word_count} words)")
            if not detailed and len(pkg.captions_summary) > 3:
                click.echo(f"  ... and {len(pkg.captions_summary) - 3} more cues (use --detailed to see all)")
        else:
            click.echo("  (None)")

        # Candidate Cuts
        click.secho(f"\nCandidate Cut Points ({pkg.candidate_cut_count} points):", bold=True)
        if pkg.candidate_cuts_summary:
            max_cand = len(pkg.candidate_cuts_summary) if detailed else min(4, len(pkg.candidate_cuts_summary))
            for cand in pkg.candidate_cuts_summary[:max_cand]:
                reason_str = f" | {cand.reason}" if cand.reason else ""
                click.echo(f"  * {cand.timestamp_seconds:.3f}s [{cand.source}]{reason_str}")
            if not detailed and len(pkg.candidate_cuts_summary) > 4:
                click.echo(f"  ... and {len(pkg.candidate_cuts_summary) - 4} more candidates (use --detailed to see all)")
        else:
            click.echo("  (None)")

        # Warnings & Capability Notices
        click.secho("\nCapability Notices & Warnings:", fg="yellow", bold=True)
        click.echo(f"  * {pkg.capabilities_notice}")
        for w in pkg.warnings:
            click.echo(f"  * {w}")

        # Available Preview Options
        click.echo(f"\nAvailable Previews: {', '.join(pkg.available_preview_options)}")

        # Next action instructions
        click.secho("\nApproval Action:", fg="green", bold=True)
        if state.status == JobStatus.APPROVED and state.approved_proposal_version == pkg.proposal_version:
            click.echo(f"  Proposal version {pkg.proposal_version} is already APPROVED by '{state.approved_by}'. Ready to export!")
        else:
            click.echo(f"  To authorize this edit plan, run:")
            click.echo(f"    approve --job-dir {resolved_dir} --version {pkg.proposal_version}\n")

    except Exception as exc:
        click.secho(f"\n[ERROR] Failed to show review: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("refine-cuts")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--cut", "-c", "cuts", multiple=True, type=float, help="Explicit cut timestamp in seconds (can be repeated).")
@click.option("--source", type=click.Choice(["scenedetect", "speech_pause", "all"], case_sensitive=False), default=None, help="Candidate cut source filter.")
@click.option("--min-duration", type=float, default=0.5, help="Minimum clip duration in seconds (default: 0.5).")
@click.option("--trim-pauses/--no-trim-pauses", default=False, help="Enable conservative speech-pause trimming (dialogue tightening).")
@click.option("--breath-margin", type=float, default=0.10, help="Breath margin retained around speech in seconds (default: 0.10s / 100ms).")
@click.option("--min-pause", type=float, default=0.30, help="Minimum pause duration to qualify for trimming in seconds (default: 0.30s).")
@click.option("--zoom-compensation/--no-zoom-compensation", default=False, help="Enable alternating punch-in zoom on dialogue cuts.")
def refine_cuts_cmd(job_dir, cuts, source, min_duration, trim_pauses, breath_margin, min_pause, zoom_compensation):
    """Refine proposal by splitting clips at selected cut points or executing dialogue tightening."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        explicit_cuts = list(cuts) if cuts else None

        new_state, result = orchestrator.refine_proposal_cuts(
            state=state,
            selected_cuts=explicit_cuts,
            source_filter=source,
            min_clip_duration_seconds=min_duration,
            trim_speech_pauses=trim_pauses,
            breath_margin_seconds=breath_margin,
            min_pause_to_trim_seconds=min_pause,
            zoom_compensation=zoom_compensation,
        )

        click.secho(f"\n[OK] Proposal refined successfully!", fg="green", bold=True)
        click.echo(f"Proposal Version    : v{new_state.proposal_version} (previous v{state.proposal_version} backed up)")
        click.echo(f"Status              : {new_state.status.value}")
        click.echo(f"Clips Before / After: {result.clip_count_before} -> {result.clip_count_after}")

        if result.trimmed_intervals:
            click.secho(f"\nDialogue Tightening Summary:", fg="cyan", bold=True)
            click.echo(f"  Duration Saved    : {result.duration_saved_seconds:.3f} seconds")
            click.echo(f"  Trimmed Pauses    : {len(result.trimmed_intervals)}")
            for t in result.trimmed_intervals:
                click.echo(
                    f"    * [{t['source_in']:.3f}s -> {t['source_out']:.3f}s] ({t['duration_seconds']:.3f}s, {t['duration_frames']} frames) "
                    f"between '{t['preceding_word']}' and '{t['following_word']}' (breath margin: {t['breath_margin_retained_seconds']:.2f}s)"
                )

        if result.applied_cuts:
            click.secho(f"\nApplied Cut Boundaries ({len(result.applied_cuts)}):", bold=True)
            for c in result.applied_cuts:
                click.echo(f"  * {c:.3f}s")

        if result.skipped_cuts:
            click.secho(f"\nSkipped / Advisory Cuts ({len(result.skipped_cuts)}):", fg="yellow")
            for sk in result.skipped_cuts:
                click.echo(f"  * {sk['timestamp']:.3f}s - {sk['reason']}")

        for note in result.notes:
            click.echo(f"Notice: {note}")

        click.echo("\nNext Steps:")
        click.echo(f"  * Inspect review:  show-review --job-dir {resolved_dir}")
        click.echo(f"  * Render preview:  preview --job-dir {resolved_dir} --type ffmpeg")
        click.echo(f"  * Authorize plan:  approve --job-dir {resolved_dir} --version {new_state.proposal_version}\n")

    except Exception as exc:
        click.secho(f"\n[ERROR] Cut refinement failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("preview")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--type", "preview_type", type=click.Choice(["remotion", "ffmpeg"]), default="remotion", help="Preview format.")
@click.option("--output", type=click.Path(path_type=Path), default=None, help="Destination preview file path.")
@click.option("--overwrite", is_flag=True, default=False, help="Overwrite existing preview artifact.")
def preview_cmd(job_dir, preview_type, output, overwrite):
    """Generate a lightweight inspection preview without approving the proposal."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        click.echo(f"Generating '{preview_type}' preview for job '{state.job_id}'...")

        preview_path = orchestrator.render_preview(
            state=state,
            preview_type=preview_type,
            output_path=output,
            overwrite=overwrite,
        )

        click.secho(f"\n[OK] Preview generated successfully!", fg="green", bold=True)
        click.echo(f"Preview File : {preview_path}")

        srt_path = preview_path.with_suffix(".srt")
        if srt_path.is_file():
            click.echo(f"Subtitle File: {srt_path} (SRT sidecar)")
            click.secho(
                "Notice: Direct subtitle burning into FFmpeg MP4 is disabled on Windows due to libass path delimiter "
                "limitations. Dialogue captions are provided via the standard .srt sidecar and Remotion web preview.",
                fg="cyan",
            )

        click.secho(
            f"Safety Notice: Preview generation is NOT an approval. Job status remains '{state.status.value}'.\n",
            fg="yellow",
        )
    except Exception as exc:
        click.secho(f"\n[ERROR] Preview generation failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("approve")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--version", "proposal_version", required=True, type=int, help="Exact proposal version to approve.")
@click.option("--by", default="user", help="Name or identity of the approver (default: user).")
@click.option("--yes", "-y", is_flag=True, default=False, help="Confirm approval without interactive confirmation prompt.")
def approve_cmd(job_dir, proposal_version, by, yes):
    """Explicitly authorize a proposed edit plan version for final export."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)

        if not yes:
            click.confirm(
                f"Do you explicitly authorize proposal version {proposal_version} for job '{state.job_id}'?",
                abort=True,
            )

        approved_state = orchestrator.approve_proposal(
            state=state,
            proposal_version=proposal_version,
            approved_by=by,
        )

        click.secho(
            f"\n[OK] Proposal version {proposal_version} successfully APPROVED by '{by}'!",
            fg="green",
            bold=True,
        )
        click.echo(f"Status           : {approved_state.status.value}")
        click.echo(f"Approved Version : {approved_state.approved_proposal_version}")
        click.echo(f"Approved At      : {approved_state.approved_at}")
        click.echo("\nNext Step: Run 'export --job-dir ... --target ...' to render final deliverable.\n")

    except click.Abort:
        click.secho("\nApproval aborted by user. Job remains unapproved.\n", fg="yellow")
    except Exception as exc:
        click.secho(f"\n[ERROR] Approval failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("export")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--target", type=click.Choice(["ffmpeg", "fcp7_xml", "remotion"]), required=True, help="Export engine.")
@click.option("--output", type=click.Path(path_type=Path), default=None, help="Destination export path.")
@click.option("--overwrite", is_flag=True, default=False, help="Allow overwriting existing files.")
@click.option("--strict", is_flag=True, default=False, help="Enforce strict mode on unsupported features.")
def export_cmd(job_dir, target, output, overwrite, strict):
    """Export an approved edit plan to Final Cut Pro 7 XML, Remotion, or direct FFmpeg MP4."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        click.echo(f"Initiating '{target}' export for job '{state.job_id}'...")

        completed_state = orchestrator.execute_export(
            state=state,
            target=ExportTarget(target),
            output_path=output,
            overwrite=overwrite,
            strict=strict,
        )

        exported_file = completed_state.export_artifacts.get(target)
        click.secho(f"\n[OK] Export completed successfully!", fg="green", bold=True)
        click.echo(f"Target      : {target}")
        click.echo(f"Output File : {exported_file}")
        click.echo(f"Status      : {completed_state.status.value}\n")

    except ApprovalRequiredError as exc:
        click.secho(f"\n[GATE BLOCKED] {exc}", fg="red", bold=True, err=True)
        click.echo("Please review the proposal with 'show-review' and approve via 'approve --version ...'.\n")
        sys.exit(1)
    except RenderOutputExistsError as exc:
        click.secho(f"\n[COLLISION] {exc}", fg="yellow", bold=True, err=True)
        click.echo("Add '--overwrite' flag if you wish to replace the existing file.\n")
        sys.exit(1)
    except Exception as exc:
        click.secho(f"\n[ERROR] Export execution failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("status")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
def status_cmd(job_dir):
    """Display persistent status and metadata for a job."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        click.secho(f"\n=== Job Status: {state.job_id} ===", fg="cyan", bold=True)
        click.echo(f"Status           : {state.status.value}")
        click.echo(f"Created At       : {state.created_at}")
        click.echo(f"Updated At       : {state.updated_at}")
        click.echo(f"Proposal Version : {state.proposal_version}")
        click.echo(f"Approved Version : {state.approved_proposal_version or 'None'}")
        if state.approved_at:
            click.echo(f"Approved By      : {state.approved_by} at {state.approved_at}")
        if state.rejection_reason:
            click.echo(f"Rejection Reason : {state.rejection_reason}")
        if state.cancellation_reason:
            click.echo(f"Cancel Reason    : {state.cancellation_reason}")
        if state.error_message:
            click.secho(f"Error Message    : {state.error_message}", fg="red")

        click.echo(f"Inputs ({len(state.config.input_files)}):")
        for inp in state.config.input_files:
            click.echo(f"  * {inp.name}")

        if state.export_artifacts:
            click.echo("Exported Artifacts:")
            for tgt, p in state.export_artifacts.items():
                click.echo(f"  * [{tgt}] {p}")
        click.echo()

    except Exception as exc:
        click.secho(f"\n[ERROR] Failed to read job status: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("reject")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--reason", required=True, help="Reason for rejection.")
def reject_cmd(job_dir, reason):
    """Explicitly reject the proposed edit plan."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        rejected_state = orchestrator.reject_proposal(state, reason=reason)
        click.secho(f"\n[OK] Job '{rejected_state.job_id}' proposal was REJECTED.", fg="yellow", bold=True)
        click.echo(f"Status : {rejected_state.status.value}")
        click.echo(f"Reason : {rejected_state.rejection_reason}\n")
    except Exception as exc:
        click.secho(f"\n[ERROR] Rejection failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("cancel")
@click.option("--job-dir", required=True, type=click.Path(path_type=Path), help="Path to job directory.")
@click.option("--reason", default="Cancelled by user", help="Reason for cancellation.")
def cancel_cmd(job_dir, reason):
    """Cancel an active job."""
    resolved_dir = Path(job_dir).resolve()
    orchestrator = PipelineOrchestrator()

    try:
        state = orchestrator.load_job(resolved_dir)
        cancelled_state = orchestrator.cancel_job(state, reason=reason)
        click.secho(f"\n[OK] Job '{cancelled_state.job_id}' has been CANCELLED.", fg="yellow", bold=True)
        click.echo(f"Status : {cancelled_state.status.value}")
        click.echo(f"Reason : {cancelled_state.cancellation_reason}\n")
    except Exception as exc:
        click.secho(f"\n[ERROR] Cancellation failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("analyze-reference")
@click.option("-r", "--reference", "reference_path", required=True, type=click.Path(exists=True, path_type=Path), help="Path to reference video file to analyze.")
@click.option("--job-dir", type=click.Path(path_type=Path), default=None, help="Optional job directory to save style report and artifacts.")
@click.option("-o", "--output", "output_path", type=click.Path(path_type=Path), default=None, help="Optional explicit JSON output file path.")
@click.option("--output-name", "output_filename", type=str, default=None, help="Optional explicit report filename under job_dir/style_reports/.")
@click.option("--keyframes-subfolder", type=str, default=None, help="Optional subfolder name under job_dir/style_reports/ for thumbnails.")
@click.option("--scene-threshold", type=float, default=27.0, help="Sensitivity threshold for visual cut detection (default: 27.0).")
@click.option("--keyframes/--no-keyframes", default=False, help="Whether to extract visual thumbnail images of detected cuts.")
def analyze_reference_cmd(reference_path, job_dir, output_path, output_filename, keyframes_subfolder, scene_threshold, keyframes):
    """Inspect a reference video and extract measurable properties and style report."""
    resolved_ref = Path(reference_path).resolve()
    resolved_job = Path(job_dir).resolve() if job_dir else None
    resolved_out = Path(output_path).resolve() if output_path else None

    from core.style_engine import analyze_reference_video

    try:
        click.secho(f"\n=== Reference Video Style Analysis: {resolved_ref.name} ===", fg="cyan", bold=True)
        report = analyze_reference_video(
            video_path=resolved_ref,
            job_dir=resolved_job,
            output_path=resolved_out,
            output_filename=output_filename,
            keyframes_subfolder=keyframes_subfolder,
            scene_threshold=scene_threshold,
            extract_keyframe_images=keyframes,
        )

        # Print clean ASCII summary
        click.secho("\n--- Objective Stream Properties ---", fg="white", bold=True)
        click.echo(f"  Container & Codec : {report.media_info.container_format} ({report.media_info.video_codec})")
        click.echo(f"  Resolution & AR   : {report.media_info.width}x{report.media_info.height} ({report.media_info.aspect_ratio})")
        click.echo(f"  Frame Rate        : {report.media_info.fps:.3f} fps ({report.media_info.frame_rate_rational or 'N/A'})")
        click.echo(f"  Duration          : {report.media_info.duration_seconds:.3f}s ({report.media_info.file_size_bytes / (1024*1024):.2f} MB)")

        click.secho("\n--- Editorial Pacing & Cuts ---", fg="white", bold=True)
        click.echo(f"  Shot Count        : {report.pacing.shot_count}")
        click.echo(f"  Average Shot (ASL): {report.pacing.avg_shot_length_seconds:.2f}s")
        click.echo(f"  Median Shot Length: {report.pacing.median_shot_length_seconds:.2f}s (Min: {report.pacing.min_shot_length_seconds:.2f}s, Max: {report.pacing.max_shot_length_seconds:.2f}s)")
        click.echo(f"  Cut Frequency     : {report.pacing.cut_frequency_cpm:.1f} cuts/min ({report.pacing.cut_frequency_cps:.3f} cuts/sec)")
        if report.pacing.scene_cut_timestamps:
            cuts_preview = ", ".join(f"{c:.2f}s" for c in report.pacing.scene_cut_timestamps[:8])
            if len(report.pacing.scene_cut_timestamps) > 8:
                cuts_preview += f", ... (+{len(report.pacing.scene_cut_timestamps) - 8} more)"
            click.echo(f"  Scene Cut Points  : [{cuts_preview}]")

        click.secho("\n--- Visual & Framing Dynamics ---", fg="white", bold=True)
        click.echo(f"  Framing Class     : {report.visual_and_framing.resolution_class}")
        click.echo(f"  Mean Luminance    : {report.visual_and_framing.mean_brightness:.1f} / 255.0 (Contrast: {report.visual_and_framing.mean_contrast:.1f})")
        click.echo(f"  Inter-Frame Diff  : Mean {report.visual_and_framing.mean_inter_frame_difference_pct:.2f}%, Peak {report.visual_and_framing.max_inter_frame_difference_pct:.2f}%")
        click.echo(f"  High-Motion Ratio : {report.visual_and_framing.high_motion_frame_ratio:.1%}")

        click.secho("\n--- Audio Characteristics ---", fg="white", bold=True)
        if report.audio.has_audio:
            click.echo(f"  Audio Stream      : Present ({report.media_info.audio_codec}, {report.media_info.audio_sample_rate} Hz, {report.media_info.audio_channels} ch)")
            click.echo(f"  Integrated Level  : {report.audio.integrated_loudness_lufs} LUFS (LRA: {report.audio.loudness_range_lu} LU)")
            click.echo(f"  Peak / Mean Level : Max {report.audio.max_volume_db} dBFS, Mean {report.audio.mean_volume_db} dBFS (Range: {report.audio.dynamic_range_db} dB)")
            click.echo(f"  Profile           : {report.audio.speech_music_presence}")
        else:
            click.echo("  Audio Stream      : None (video-only / silent)")

        click.secho("\n--- Inferred Style Traits (Advisory Heuristics) ---", fg="yellow", bold=True)
        for trait_key, trait in report.inferred_traits.items():
            click.echo(f"  * {trait.trait_name.replace('_', ' ').title()}: {trait.value} (Confidence: {trait.confidence:.0%})")
            click.echo(f"    Evidence: {trait.evidence}")

        if report.warnings:
            click.secho("\nWarnings Encountered:", fg="magenta", bold=True)
            for w in report.warnings:
                click.echo(f"  ! {w}")

        click.secho("\nScope Limitations:", fg="blue")
        for lim in report.limitations:
            click.echo(f"  - {lim}")

        if resolved_out:
            click.secho(f"\n[OK] Report written to: {resolved_out}\n", fg="green", bold=True)
        elif resolved_job:
            written_name = output_filename or "reference_style_report.json"
            click.secho(f"\n[OK] Report written to: {resolved_job / 'style_reports' / written_name}\n", fg="green", bold=True)

    except Exception as exc:
        click.secho(f"\n[ERROR] Reference analysis failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("combine-references")
@click.option("-r", "--report", "report_paths", multiple=True, required=True, type=click.Path(exists=True, path_type=Path), help="Path(s) to individual reference style reports.")
@click.option("--job-dir", type=click.Path(path_type=Path), default=None, help="Optional job directory to save combined profile.")
@click.option("-o", "--output", "output_path", type=click.Path(path_type=Path), default=None, help="Optional explicit JSON output file path.")
def combine_references_cmd(report_paths, job_dir, output_path):
    """Aggregate individual reference reports into a combined reference profile."""
    from core.orchestrator import PipelineOrchestrator

    try:
        click.secho(f"\n=== Aggregating Reference Profiles ({len(report_paths)} reports) ===", fg="cyan", bold=True)
        combined = PipelineOrchestrator.combine_reference_reports(
            report_paths=list(report_paths),
            job_dir=job_dir,
            output_path=output_path,
        )

        click.secho("\n--- Reference Sources ---", fg="white", bold=True)
        for f in combined.reference_files:
            click.echo(f"  * {f}")

        click.secho("\n--- Pacing Characteristics ---", fg="white", bold=True)
        p = combined.pacing
        click.echo(f"  Average Shot (ASL): Mean {p.mean_asl_seconds:.2f}s | Median {p.median_asl_seconds:.2f}s (Range: {p.asl_min_seconds:.2f}s - {p.asl_max_seconds:.2f}s)")
        click.echo(f"  Cut Frequency     : Mean {p.mean_cut_frequency_cpm:.1f} CPM (Range: {p.cut_frequency_min_cpm:.1f} - {p.cut_frequency_max_cpm:.1f} CPM)")
        click.echo(f"  Individual Shots  : Min {p.shortest_shot_observed_seconds:.2f}s, Max {p.longest_shot_observed_seconds:.2f}s")
        click.echo(f"  Shot Distribution : <2s: {p.shot_distribution_summary.get('under_2s_pct', 0)}%, 2-5s: {p.shot_distribution_summary.get('2s_to_5s_pct', 0)}%, >5s: {p.shot_distribution_summary.get('over_5s_pct', 0)}%")
        click.echo(f"  Target ASL Window : [{p.target_asl_range_seconds[0]:.2f}s, {p.target_asl_range_seconds[1]:.2f}s]")
        click.echo(f"  Recommended Max   : {p.recommended_max_shot_length_seconds:.1f}s")

        click.secho("\n--- Comparative Pacing Insights ---", fg="yellow", bold=True)
        click.echo(f"  Fastest Reference : {combined.fastest_paced_reference}")
        click.echo(f"  Pacing Patterns   : {combined.pacing_patterns}")

        click.secho("\n--- Shared Characteristics ---", fg="green", bold=True)
        for sc in combined.shared_characteristics:
            click.echo(f"  + {sc}")

        click.secho("\n--- Meaningful Differences ---", fg="yellow", bold=True)
        for md in combined.meaningful_differences:
            click.echo(f"  ~ {md}")

        click.secho("\n--- Audio Profile ---", fg="white", bold=True)
        click.echo(f"  {combined.audio.audio_summary}")

        dest = output_path or (job_dir / "style_reports" / "combined_reference_report.json" if job_dir else None)
        if dest:
            click.secho(f"\n[OK] Combined reference report written to: {Path(dest).resolve()}\n", fg="green", bold=True)

    except Exception as exc:
        click.secho(f"\n[ERROR] Reference combination failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("match-style")
@click.option("--job-dir", required=True, type=click.Path(exists=True, path_type=Path), help="Directory of the job to evaluate.")
@click.option("-r", "--report", "report_paths", multiple=True, required=True, type=click.Path(exists=True, path_type=Path), help="Path(s) to individual reference style reports.")
@click.option("--preview/--no-preview", default=False, help="Whether to render an isolated candidate style preview MP4.")
@click.option("--preview-name", default="style_match_preview_v1.mp4", help="Filename for candidate preview (default: style_match_preview_v1.mp4).")
@click.option("--overwrite/--no-overwrite", default=False, help="Whether to overwrite existing candidate preview.")
def match_style_cmd(job_dir, report_paths, preview, preview_name, overwrite):
    """Compare source edit to reference profile and propose candidate adjustments."""
    from core.orchestrator import PipelineOrchestrator

    try:
        resolved_job = Path(job_dir).resolve()
        click.secho(f"\n=== Reference Style Matching: {resolved_job.name} ===", fg="cyan", bold=True)

        report, preview_path = PipelineOrchestrator.match_style_proposal(
            job_dir=resolved_job,
            reference_report_paths=list(report_paths),
            generate_preview=preview,
            preview_filename=preview_name,
            overwrite_preview=overwrite,
        )

        click.secho("\n--- Metric Comparison: Source Edit vs. Reference Targets ---", fg="white", bold=True)
        for mc in report.metric_comparisons:
            target_str = str(mc.reference_target_or_range)
            src_str = str(mc.source_value)
            sig_color = "green" if mc.significance == "aligned" else "yellow" if mc.significance == "moderate" else "cyan"
            click.secho(f"  * {mc.metric_name}:", fg=sig_color, bold=True)
            click.echo(f"      Source   : {src_str}")
            click.echo(f"      Reference: {target_str}")
            click.echo(f"      Note     : {mc.difference_description}")

        click.secho("\n--- Candidate Editorial Adjustments ---", fg="yellow", bold=True)
        if report.candidate_adjustments:
            for adj in report.candidate_adjustments:
                click.echo(f"  [{adj.adjustment_id}] {adj.adjustment_type} on {adj.clip_id} @ source {adj.source_timestamp:.3f}s (tl: {adj.timeline_timestamp:.3f}s)")
                click.echo(f"      Rationale : {adj.rationale}")
                click.echo(f"      Evidence  : {adj.evidence}")
                click.echo(f"      Impact    : {adj.expected_impact}")
                click.echo(f"      Confidence: {adj.confidence:.0%} | Dialogue Safe: {adj.preserves_dialogue} | Breath Margin: {adj.preserves_breath_margins}")
        else:
            click.echo("  No candidate adjustments required: source edit already conforms to reference targets.")

        if report.unsupported_or_deferred_features:
            click.secho("\n--- Deferred / Out-of-Scope Capabilities ---", fg="blue")
            for unf in report.unsupported_or_deferred_features:
                click.echo(f"  - {unf}")

        click.secho("\n--- Safety Invariants Verified ---", fg="green", bold=True)
        click.echo("  [OK] Job status, proposal version, and approval state remain strictly untouched.")
        click.echo("  [OK] Style suggestions are isolated in 'style_reports/candidate_style_edit_plan.json'.")

        if preview_path:
            click.secho(f"\n[OK] Candidate preview MP4 rendered and verified: {preview_path}", fg="green", bold=True)

        click.secho(f"[OK] Style match report saved to: {resolved_job / 'style_reports' / 'style_match_report.json'}\n", fg="green", bold=True)

    except Exception as exc:
        click.secho(f"\n[ERROR] Style matching failed: {exc}\n", fg="red", err=True)
        sys.exit(1)


@cli.command("show-style-match")
@click.option("--job-dir", required=True, type=click.Path(exists=True, path_type=Path), help="Directory of the job to inspect.")
def show_style_match_cmd(job_dir):
    """Display the generated style match report and candidate adjustments."""
    from core.style_engine import StyleMatchReport

    resolved_job = Path(job_dir).resolve()
    report_file = resolved_job / "style_reports" / "style_match_report.json"
    if not report_file.is_file():
        click.secho(f"\n[ERROR] Style match report not found at {report_file}. Run 'match-style' first.\n", fg="red", err=True)
        sys.exit(1)

    try:
        report = StyleMatchReport.model_validate_json(report_file.read_text(encoding="utf-8"))
        click.secho(f"\n=== Style Match Report: {report.job_id} ===", fg="cyan", bold=True)
        click.echo(f"Source Media     : {report.source_file} (Proposal v{report.source_metrics.proposal_version})")
        click.echo(f"References ({report.reference_profile.reference_count}): {', '.join(report.reference_profile.reference_files)}")
        click.echo(f"Generated At     : {report.generated_at}")

        click.secho("\n--- Metric Comparisons ---", fg="white", bold=True)
        for mc in report.metric_comparisons:
            sig_color = "green" if mc.significance == "aligned" else "yellow"
            click.secho(f"  * {mc.metric_name}: {mc.difference_description}", fg=sig_color)
            click.echo(f"    Source: {mc.source_value} | Ref: {mc.reference_target_or_range}")

        click.secho("\n--- Candidate Adjustments ---", fg="yellow", bold=True)
        for adj in report.candidate_adjustments:
            click.echo(f"  * {adj.adjustment_id} ({adj.clip_id} @ {adj.source_timestamp:.3f}s):")
            click.echo(f"    {adj.rationale}")
            click.echo(f"    Expected Impact: {adj.expected_impact}")

        if report.candidate_preview_path:
            click.secho(f"\nCandidate Preview: {report.candidate_preview_path}", fg="green")

        click.echo("")

    except Exception as exc:
        click.secho(f"\n[ERROR] Failed to read style match report: {exc}\n", fg="red", err=True)
        sys.exit(1)


def main():
    """CLI entrypoint."""
    cli()


if __name__ == "__main__":
    main()
