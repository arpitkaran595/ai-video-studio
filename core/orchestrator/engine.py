"""
core.orchestrator.engine — Workflow Orchestrator & Mandatory Approval Gate Engine

Connects media probing, proxy generation, transcription, scene detection, edit plan
synthesis, review package generation, and export dispatch into a deterministic workflow.
Strictly enforces explicit user approval gates prior to final rendering.
"""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from core.analyzer.audio_extractor import AudioExtractionError, NoAudioStreamError
from core.analyzer.probing import MediaNotFoundError, probe_media
from core.analyzer.proxy_generator import generate_proxy
from core.analyzer.scene_detector import detect_scenes
from core.analyzer.transcriber import TranscriptionError, transcribe
from core.exporters.ffmpeg_builder import RenderOutputExistsError
from core.orchestrator.dispatcher import ExportDispatcher, ExportResult
from core.orchestrator.exceptions import (
    ApprovalRequiredError,
    InvalidStateTransitionError,
    JobCancelledError,
    OrchestratorError,
)
from core.orchestrator.models import (
    CandidateCutSummary,
    CaptionSummary,
    ClipSummary,
    ExportTarget,
    JobConfig,
    JobState,
    JobStatus,
    ReviewPackage,
)
from core.orchestrator.state_machine import assert_valid_transition, transition_state
from core.timeline.converters import (
    export_captions_to_srt,
    format_srt_timestamp,
    media_metadata_to_reference,
    scene_cuts_to_candidate_points,
    transcription_to_caption_cues,
)
from core.timeline.refiner import RefinementResult, refine_edit_plan_with_cuts
from core.timeline.manifest import load_edit_plan_manifest, save_edit_plan_manifest
from core.timeline.models import CandidateCutPoint, ClipPlan, EditPlan, TimelineSettings


def save_job_state(state: JobState, file_path: Path) -> Path:
    """Serialize and write a JobState record to disk."""
    target = Path(file_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    return target


def load_job_state(file_path: Path) -> JobState:
    """Load and validate a JobState record from disk."""
    target = Path(file_path).resolve()
    if not target.is_file():
        raise FileNotFoundError(f"Job state file not found: {target}")
    return JobState.model_validate_json(target.read_text(encoding="utf-8"))


def build_review_package(
    plan: EditPlan,
    proposal_version: int,
    warnings: Optional[List[str]] = None,
) -> ReviewPackage:
    """Construct a structured ReviewPackage deliverable from a canonical EditPlan."""
    clips_summary = [
        ClipSummary(
            id=c.id,
            media_id=c.media_id,
            source_in=c.source_in,
            source_out=c.source_out,
            timeline_start=c.timeline_start,
            duration=c.duration,
            track=c.track,
            rationale=c.rationale,
        )
        for c in plan.clips
    ]

    captions_summary = [
        CaptionSummary(
            id=cap.id,
            timeline_start=cap.timeline_start,
            timeline_end=cap.timeline_end,
            duration=cap.duration,
            text=cap.text,
            word_count=len(cap.words),
        )
        for cap in plan.captions
    ]

    candidates_summary = [
        CandidateCutSummary(
            timestamp_seconds=cp.timestamp_seconds,
            source=cp.source,
            score=cp.score,
            reason=cp.metadata.get("reason"),
        )
        for cp in plan.candidate_cut_points
    ]

    return ReviewPackage(
        proposal_version=proposal_version,
        plan_id=plan.plan_id,
        total_duration_seconds=plan.total_duration_seconds,
        total_duration_frames=plan.total_duration_frames,
        aspect_ratio=plan.settings.target_resolution.aspect_ratio,
        resolution=plan.settings.target_resolution,
        fps=plan.settings.fps,
        clip_count=len(plan.clips),
        clips_summary=clips_summary,
        caption_count=len(plan.captions),
        captions_summary=captions_summary,
        candidate_cut_count=len(plan.candidate_cut_points),
        candidate_cuts_summary=candidates_summary,
        warnings=warnings or [],
        available_preview_options=["remotion_manifest", "ffmpeg_sequential_preview"],
    )


class PipelineOrchestrator:
    """
    Main orchestration engine managing the end-to-end studio workflow.
    Guarantees that final video exports cannot execute without explicit user approval
    tied to the current proposal version.
    """

    def __init__(self, base_jobs_dir: Optional[Path] = None):
        self.base_jobs_dir = Path(base_jobs_dir).resolve() if base_jobs_dir else None

    def _state_file_path(self, job_dir: Path) -> Path:
        return Path(job_dir) / "job_state.json"

    def _edit_plan_path(self, job_dir: Path) -> Path:
        return Path(job_dir) / "edit_plan.json"

    def create_job(self, config: JobConfig) -> JobState:
        """
        Create a new orchestration job and initialize its directory and state file.

        Args:
            config: JobConfig containing user-supplied input files and parameters.

        Returns:
            Initial JobState in CREATED status.

        Raises:
            MediaNotFoundError: If any of the user-selected input files do not exist.
        """
        # Validate that all input files physically exist
        for input_file in config.input_files:
            p = Path(input_file).resolve()
            if not p.is_file():
                raise MediaNotFoundError(f"Input file not found on disk: {p}")

        # Initialize job directory
        config.job_dir.mkdir(parents=True, exist_ok=True)

        state = JobState(
            job_id=config.job_id,
            status=JobStatus.CREATED,
            config=config,
            created_at=datetime.now(timezone.utc).isoformat(),
            updated_at=datetime.now(timezone.utc).isoformat(),
            proposal_version=0,
        )

        save_job_state(state, self._state_file_path(config.job_dir))
        return state

    def load_job(self, job_dir: Path) -> JobState:
        """Load an existing job state from a job directory."""
        return load_job_state(self._state_file_path(job_dir))

    def run_analysis(self, state: JobState) -> JobState:
        """
        Run media analysis, transcription, scene detection, and synthesize an edit proposal.

        Transitions:
        CREATED → ANALYZING → PROPOSAL_READY → AWAITING_APPROVAL

        Args:
            state: Current JobState (must be in CREATED, ANALYZING, or AWAITING_APPROVAL status).

        Returns:
            Updated JobState in AWAITING_APPROVAL status with ReviewPackage.

        Raises:
            InvalidStateTransitionError: If called from an invalid status.
        """
        job_dir = Path(state.config.job_dir)
        state_file = self._state_file_path(job_dir)

        # Transition to ANALYZING
        state = transition_state(state, JobStatus.ANALYZING)
        save_job_state(state, state_file)

        try:
            probed_media: Dict[str, Any] = {}
            proxy_paths: Dict[str, Path] = {}
            transcriptions: Dict[str, Any] = {}
            scene_cuts: Dict[str, List[float]] = {}
            analysis_warnings: List[str] = []

            # 1. Media Probing
            for idx, input_path in enumerate(state.config.input_files):
                media_id = f"media_{idx + 1}"
                meta = probe_media(input_path)
                probed_media[media_id] = meta

            # 2. Proxy Generation (only when requested)
            if state.config.generate_proxies:
                proxies_dir = job_dir / "proxies"
                proxies_dir.mkdir(parents=True, exist_ok=True)
                for media_id, meta in probed_media.items():
                    res = generate_proxy(
                        source_path=meta.file_path,
                        output_dir=proxies_dir,
                        settings=state.config.proxy_settings,
                    )
                    proxy_paths[media_id] = res.proxy_path

            # 3. Speech Transcription (if requested and audio is present)
            if state.config.run_transcription:
                for media_id, meta in probed_media.items():
                    if meta.has_audio:
                        try:
                            trans_res = transcribe(
                                source_path=meta.file_path,
                                settings=state.config.transcription_settings,
                            )
                            transcriptions[media_id] = trans_res
                        except (TranscriptionError, AudioExtractionError, NoAudioStreamError) as exc:
                            analysis_warnings.append(
                                f"Transcription notice for '{meta.file_name}': {type(exc).__name__}: {exc}"
                            )
                        except Exception as exc:
                            analysis_warnings.append(
                                f"Transcription error for '{meta.file_name}': {type(exc).__name__}: {exc}"
                            )

            # 4. Scene Detection (if requested and video is present)
            scene_threshold = state.config.scene_threshold if state.config.scene_threshold is not None else 27.0
            if state.config.scene_threshold is not None and state.config.scene_threshold < 20.0:
                analysis_warnings.append(
                    f"Notice: Lower scene detection threshold ({scene_threshold}) active; "
                    "may produce false-positive cut candidates on motion, lighting changes, or noise."
                )

            if state.config.run_scene_detection:
                for media_id, meta in probed_media.items():
                    if meta.has_video:
                        try:
                            cuts = detect_scenes(meta.file_path, threshold=scene_threshold)
                            scene_cuts[media_id] = cuts
                        except Exception as exc:
                            analysis_warnings.append(
                                f"Scene detection error for '{meta.file_name}': {type(exc).__name__}: {exc}"
                            )
                            scene_cuts[media_id] = []

            # 5. Synthesize Canonical EditPlan
            settings = TimelineSettings(
                target_resolution=state.config.target_resolution,
                fps=state.config.target_fps,
            )

            media_references = {
                m_id: media_metadata_to_reference(m_id, meta)
                for m_id, meta in probed_media.items()
            }

            clips: List[ClipPlan] = []
            captions = []
            candidates: List[CandidateCutPoint] = []
            current_frame = 0

            for idx, (m_id, meta) in enumerate(probed_media.items()):
                raw_duration = meta.duration_seconds or 0.0
                # Snap duration to discrete frame boundary (minimum 1 frame)
                total_frames = max(1, settings.seconds_to_frames(raw_duration))
                snapped_duration = settings.frames_to_seconds(total_frames)

                # Guard against snapping exceeding raw file duration
                if raw_duration > 0.0 and snapped_duration > raw_duration + 0.001:
                    total_frames = max(1, int(raw_duration * settings.fps))
                    snapped_duration = settings.frames_to_seconds(total_frames)

                clip_start_sec = settings.frames_to_seconds(current_frame)
                clip_dur_sec = round(snapped_duration, 4)

                rationale = (
                    f"Rough cut {idx + 1} from '{meta.file_name}' [0.000s -> {clip_dur_sec:.3f}s] "
                    f"({total_frames} frames @ {settings.fps}fps, frame-aligned)"
                )

                clip = ClipPlan(
                    id=f"clip_{idx + 1}",
                    media_id=m_id,
                    source_in=0.0,
                    source_out=clip_dur_sec,
                    timeline_start=round(clip_start_sec, 4),
                    duration=clip_dur_sec,
                    track="V1",
                    speed=1.0,
                    rationale=rationale,
                    tags=["rough_cut", f"media:{m_id}"],
                )
                clips.append(clip)

                # Attach synchronized captions with frame-aligned timeline offset
                if m_id in transcriptions:
                    cues = transcription_to_caption_cues(
                        transcription=transcriptions[m_id],
                        timeline_offset=clip_start_sec,
                    )
                    captions.extend(cues)

                    # Extract natural speech pause candidates between segments
                    trans_segs = transcriptions[m_id].segments
                    if trans_segs and len(trans_segs) > 1:
                        for s_idx in range(1, len(trans_segs)):
                            prev_s = trans_segs[s_idx - 1]
                            curr_s = trans_segs[s_idx]
                            pause_len = curr_s.start - prev_s.end
                            if pause_len >= 0.25:
                                pause_mid = round((prev_s.end + curr_s.start) / 2.0, 4)
                                if pause_mid < clip_dur_sec:
                                    candidates.append(
                                        CandidateCutPoint(
                                            timestamp_seconds=round(clip_start_sec + pause_mid, 4),
                                            source="speech_pause",
                                            score=None,
                                            metadata={
                                                "reason": f"Natural speech pause ({pause_len:.2f}s) between spoken phrases in '{meta.file_name}'",
                                                "media_id": m_id,
                                                "pause_duration": round(pause_len, 3),
                                            },
                                        )
                                    )

                # Attach visual scene cut candidates with explainable reasons
                if m_id in scene_cuts and scene_cuts[m_id]:
                    for cut_sec in scene_cuts[m_id]:
                        if cut_sec < clip_dur_sec:
                            candidates.append(
                                CandidateCutPoint(
                                    timestamp_seconds=round(clip_start_sec + cut_sec, 4),
                                    source="scenedetect",
                                    score=None,
                                    metadata={
                                        "reason": f"Visual content change detected by PySceneDetect in '{meta.file_name}' at {cut_sec:.3f}s (threshold: {scene_threshold})",
                                        "media_id": m_id,
                                        "threshold": scene_threshold,
                                    },
                                )
                            )

                # Add clip boundary transition candidate (except for the last clip)
                if idx < len(probed_media) - 1:
                    candidates.append(
                        CandidateCutPoint(
                            timestamp_seconds=round(clip_start_sec + clip_dur_sec, 4),
                            source="clip_boundary",
                            score=1.0,
                            metadata={
                                "reason": f"Sequential boundary cut transition between input #{idx + 1} and #{idx + 2}",
                                "media_id": m_id,
                            },
                        )
                    )

                current_frame += total_frames

            plan = EditPlan(
                schema_version="1.0.0",
                plan_id=f"plan_{state.job_id}_v1",
                title=f"Edit Proposal for {state.job_id}",
                settings=settings,
                media_references=media_references,
                clips=clips,
                captions=captions,
                candidate_cut_points=candidates,
                metadata={
                    "job_id": state.job_id,
                    "style_id": state.config.style_id,
                    "generated_by": "PipelineOrchestrator",
                },
            ).with_deterministic_order()

            # Save EditPlan manifest
            plan_file = self._edit_plan_path(job_dir)
            save_edit_plan_manifest(plan, plan_file)

            # Build ReviewPackage
            proposal_version = 1
            review_warnings = [
                "Notice: Reference-video automated style matching is not implemented.",
                "Edit plan uses default vertical layout and linear clip sequencing.",
            ] + analysis_warnings
            review_pkg = build_review_package(
                plan=plan,
                proposal_version=proposal_version,
                warnings=review_warnings,
            )

            # Intermediate transition: PROPOSAL_READY
            state = transition_state(
                state,
                JobStatus.PROPOSAL_READY,
                proposal_version=proposal_version,
                edit_plan_path=plan_file,
                probed_media=probed_media,
                proxy_paths=proxy_paths,
                review_package=review_pkg,
            )
            save_job_state(state, state_file)

            # Mandatory Gate Transition: AWAITING_APPROVAL
            state = transition_state(state, JobStatus.AWAITING_APPROVAL)
            save_job_state(state, state_file)
            return state

        except Exception as exc:
            state = transition_state(state, JobStatus.FAILED, error_message=str(exc))
            save_job_state(state, state_file)
            raise

    def approve_proposal(
        self,
        state: JobState,
        proposal_version: int,
        approved_by: str = "user",
    ) -> JobState:
        """
        Explicitly approve a specific proposal version.

        Transitions:
        AWAITING_APPROVAL → APPROVED

        Args:
            state: Existing JobState in AWAITING_APPROVAL status.
            proposal_version: The exact proposal version being authorized.
            approved_by: User or identity submitting approval.

        Returns:
            Updated JobState in APPROVED status.

        Raises:
            ApprovalRequiredError: If proposal_version does not match state.proposal_version.
            InvalidStateTransitionError: If state is not in AWAITING_APPROVAL or PROPOSAL_READY.
        """
        if state.status not in {JobStatus.AWAITING_APPROVAL, JobStatus.PROPOSAL_READY}:
            raise InvalidStateTransitionError(
                f"Cannot approve job '{state.job_id}' in status '{state.status.value}'. Must be AWAITING_APPROVAL."
            )

        if proposal_version != state.proposal_version:
            raise ApprovalRequiredError(
                f"Approval version mismatch for job '{state.job_id}': proposal is currently at version "
                f"{state.proposal_version}, but approval was submitted for version {proposal_version}. "
                f"Explicit review of the current proposal version is required."
            )

        state = transition_state(
            state,
            JobStatus.APPROVED,
            approved_proposal_version=proposal_version,
            approved_at=datetime.now(timezone.utc).isoformat(),
            approved_by=approved_by,
        )
        save_job_state(state, self._state_file_path(state.config.job_dir))
        return state

    def reject_proposal(self, state: JobState, reason: str) -> JobState:
        """
        Explicitly reject the proposed edit plan.

        Transitions:
        AWAITING_APPROVAL → REJECTED

        Args:
            state: Existing JobState.
            reason: Explanation of rejection.

        Returns:
            Updated JobState in REJECTED status.
        """
        if state.status not in {JobStatus.AWAITING_APPROVAL, JobStatus.PROPOSAL_READY}:
            raise InvalidStateTransitionError(
                f"Cannot reject job '{state.job_id}' in status '{state.status.value}'. Must be AWAITING_APPROVAL."
            )

        state = transition_state(
            state,
            JobStatus.REJECTED,
            rejection_reason=reason,
        )
        save_job_state(state, self._state_file_path(state.config.job_dir))
        return state

    def cancel_job(self, state: JobState, reason: str) -> JobState:
        """
        Cancel an active job. Terminal states (COMPLETED, CANCELLED) cannot be cancelled.

        Transitions:
        ANY NON-TERMINAL → CANCELLED
        """
        if state.status in {JobStatus.COMPLETED, JobStatus.CANCELLED}:
            raise InvalidStateTransitionError(
                f"Cannot cancel job '{state.job_id}' in terminal status '{state.status.value}'."
            )

        state = transition_state(
            state,
            JobStatus.CANCELLED,
            cancellation_reason=reason,
        )
        save_job_state(state, self._state_file_path(state.config.job_dir))
        return state

    def update_proposal(self, state: JobState, updated_plan: EditPlan) -> JobState:
        """
        Update the edit plan with manual or automated changes.
        CRITICAL GUARD: If the proposal was previously APPROVED, updating the plan
        strictly INVALIDATES that approval and returns the job to AWAITING_APPROVAL.

        Args:
            state: Existing JobState.
            updated_plan: New EditPlan instance.

        Returns:
            Updated JobState with incremented proposal_version in AWAITING_APPROVAL status.
        """
        if state.status in {JobStatus.COMPLETED, JobStatus.CANCELLED, JobStatus.RENDERING}:
            raise InvalidStateTransitionError(
                f"Cannot update proposal for job '{state.job_id}' in status '{state.status.value}'."
            )

        job_dir = Path(state.config.job_dir)
        new_version = state.proposal_version + 1

        # Preserve previous version manifests before overwriting
        prev_plan_file = self._edit_plan_path(job_dir)
        if prev_plan_file.exists():
            backup_plan_file = job_dir / f"edit_plan_v{state.proposal_version}.json"
            shutil.copy2(prev_plan_file, backup_plan_file)

        prev_state_file = self._state_file_path(job_dir)
        if prev_state_file.exists():
            backup_state_file = job_dir / f"job_state_v{state.proposal_version}.json"
            shutil.copy2(prev_state_file, backup_state_file)

        # Save new plan
        plan_file = self._edit_plan_path(job_dir)
        save_edit_plan_manifest(updated_plan.with_deterministic_order(), plan_file)

        # Generate new ReviewPackage
        new_review = build_review_package(
            plan=updated_plan,
            proposal_version=new_version,
            warnings=["Proposal updated; previous approvals (if any) are invalidated."],
        )

        # Transition back to AWAITING_APPROVAL, invalidating previous approval
        state = transition_state(
            state,
            JobStatus.AWAITING_APPROVAL,
            proposal_version=new_version,
            approved_proposal_version=None,
            approved_at=None,
            approved_by=None,
            edit_plan_path=plan_file,
            review_package=new_review,
        )
        save_job_state(state, self._state_file_path(job_dir))
        return state

    def refine_proposal_cuts(
        self,
        state: JobState,
        selected_cuts: Optional[List[float]] = None,
        source_filter: Optional[str] = None,
        min_clip_duration_seconds: float = 0.5,
        trim_speech_pauses: bool = False,
        breath_margin_seconds: float = 0.10,
        min_pause_to_trim_seconds: float = 0.30,
        zoom_compensation: bool = False,
    ) -> Tuple[JobState, RefinementResult]:
        """
        Refine the current proposed EditPlan by splitting clips at selected candidate cuts
        or executing dialogue tightening with safe speech-pause trimming.

        Produces a new proposal version (e.g. v2, v3), preserves previous proposal files as
        edit_plan_v{N}.json and job_state_v{N}.json, and keeps status in AWAITING_APPROVAL.
        Invalidates any prior approval.

        Args:
            state: Existing JobState.
            selected_cuts: Optional explicit list of cut timestamps in seconds.
            source_filter: Filter candidate cut points by source ('scenedetect', 'speech_pause', etc.)
                           if selected_cuts is None.
            min_clip_duration_seconds: Minimum clip duration to enforce (default: 0.5s).
            trim_speech_pauses: Whether to activate conservative dialogue tightening mode.
            breath_margin_seconds: Safety buffer retained around speech (default: 0.10s / 100ms).
            min_pause_to_trim_seconds: Minimum pause duration to qualify for trimming (default: 0.30s).
            zoom_compensation: Optional alternating punch-in zoom on dialogue cuts (default: False).

        Returns:
            Tuple of (updated JobState, RefinementResult).
        """
        if not state.edit_plan_path or not state.edit_plan_path.is_file():
            raise OrchestratorError(f"Cannot refine cuts: EditPlan manifest not found for job '{state.job_id}'.")

        current_plan = load_edit_plan_manifest(state.edit_plan_path)

        refinement_result = refine_edit_plan_with_cuts(
            plan=current_plan,
            selected_cut_seconds=selected_cuts,
            source_filter=source_filter,
            min_clip_duration_seconds=min_clip_duration_seconds,
            trim_speech_pauses=trim_speech_pauses,
            breath_margin_seconds=breath_margin_seconds,
            min_pause_to_trim_seconds=min_pause_to_trim_seconds,
            zoom_compensation=zoom_compensation,
        )

        new_state = self.update_proposal(state, refinement_result.refined_plan)
        return new_state, refinement_result

    def render_preview(
        self,
        state: JobState,
        preview_type: str = "remotion",
        output_path: Optional[Path] = None,
        overwrite: bool = False,
    ) -> Path:
        """
        Generate a reviewable preview artifact for user inspection.
        CRITICAL SAFETY RULE: Generating a preview NEVER treats the preview as final
        approval and does NOT alter the approval status.

        Args:
            state: Existing JobState.
            preview_type: 'remotion' (manifest) or 'ffmpeg' (MP4 render).
            output_path: Optional explicit output path.
            overwrite: Whether to overwrite existing preview files.

        Returns:
            Path of the generated preview deliverable.
        """
        if not state.edit_plan_path or not state.edit_plan_path.is_file():
            raise OrchestratorError(f"Cannot render preview: EditPlan manifest not found for job '{state.job_id}'.")

        plan = load_edit_plan_manifest(state.edit_plan_path)
        job_dir = Path(state.config.job_dir)

        if preview_type == "remotion":
            dest = Path(output_path).resolve() if output_path else job_dir / "preview_remotion_manifest.json"
            res = ExportDispatcher.dispatch(
                plan=plan,
                target=ExportTarget.REMOTION,
                output_path=dest,
                overwrite=overwrite,
                strict=False,
            )
            if plan.captions:
                try:
                    export_captions_to_srt(plan.captions, dest.with_suffix(".srt"))
                except Exception:
                    pass
            return res.output_path

        elif preview_type == "ffmpeg":
            dest = Path(output_path).resolve() if output_path else job_dir / "preview_ffmpeg.mp4"
            res = ExportDispatcher.dispatch(
                plan=plan,
                target=ExportTarget.FFMPEG,
                output_path=dest,
                overwrite=overwrite,
                strict=False,
            )
            if plan.captions:
                try:
                    export_captions_to_srt(plan.captions, dest.with_suffix(".srt"))
                except Exception:
                    pass
            return res.output_path

        else:
            raise OrchestratorError(f"Unknown preview type '{preview_type}'. Supported: 'remotion', 'ffmpeg'.")

    def execute_export(
        self,
        state: JobState,
        target: ExportTarget,
        output_path: Optional[Path] = None,
        overwrite: bool = False,
        strict: bool = False,
    ) -> JobState:
        """
        Execute final render/export of an approved EditPlan.

        MANDATORY APPROVAL GATE:
        1. Job must be in APPROVED status.
        2. approved_proposal_version must strictly equal proposal_version.

        Transitions:
        APPROVED → RENDERING → COMPLETED (or FAILED)

        Args:
            state: Existing JobState.
            target: ExportTarget destination.
            output_path: Optional output path.
            overwrite: Whether to overwrite existing files.
            strict: Enforce strict mode for unsupported feature validation.

        Returns:
            Updated JobState in COMPLETED status with export artifact recorded.

        Raises:
            ApprovalRequiredError: If not approved or if approval was invalidated.
            InvalidStateTransitionError: If job status is not APPROVED.
        """
        # Mandatory Approval Verification
        if state.status != JobStatus.APPROVED:
            raise ApprovalRequiredError(
                f"Final export blocked: Job '{state.job_id}' is in status '{state.status.value}'. "
                f"Mandatory user approval is required before final render."
            )

        if state.approved_proposal_version != state.proposal_version:
            raise ApprovalRequiredError(
                f"Final export blocked: Job '{state.job_id}' approval is invalid. "
                f"Approved version is {state.approved_proposal_version}, but current proposal is version "
                f"{state.proposal_version}. Please approve the current version before exporting."
            )

        job_dir = Path(state.config.job_dir)
        state_file = self._state_file_path(job_dir)

        if not state.edit_plan_path or not state.edit_plan_path.is_file():
            raise OrchestratorError(f"EditPlan manifest not found for job '{state.job_id}'.")

        plan = load_edit_plan_manifest(state.edit_plan_path)

        # Determine target output file
        if output_path:
            dest = Path(output_path).resolve()
        else:
            if target == ExportTarget.FFMPEG:
                dest = job_dir / f"{state.job_id}_final.mp4"
            elif target == ExportTarget.FCP7_XML:
                dest = job_dir / f"{state.job_id}_sequence.xml"
            elif target == ExportTarget.REMOTION:
                dest = job_dir / f"{state.job_id}_remotion_manifest.json"
            else:
                dest = job_dir / f"{state.job_id}_export.out"

        # Preflight destination collision check BEFORE mutating state to RENDERING
        if dest.exists() and not overwrite:
            raise RenderOutputExistsError(f"Export target file already exists on disk: {dest}")

        # Transition to RENDERING
        state = transition_state(state, JobStatus.RENDERING)
        save_job_state(state, state_file)

        try:
            result = ExportDispatcher.dispatch(
                plan=plan,
                target=target,
                output_path=dest,
                overwrite=overwrite,
                strict=strict,
            )

            artifacts = dict(state.export_artifacts)
            artifacts[target.value] = result.output_path

            state = transition_state(
                state,
                JobStatus.COMPLETED,
                export_artifacts=artifacts,
            )
            save_job_state(state, state_file)
            return state

        except Exception as exc:
            state = transition_state(
                state,
                JobStatus.FAILED,
                error_message=str(exc),
            )
            save_job_state(state, state_file)
            raise

    @classmethod
    def analyze_reference_style(
        cls,
        job_dir: Union[str, Path],
        reference_path: Union[str, Path],
        scene_threshold: Optional[float] = None,
        extract_keyframe_images: bool = False,
        output_filename: Optional[str] = None,
        keyframes_subfolder: Optional[str] = None,
    ) -> Any:
        """
        Analyze a user-supplied reference video and persist the report under the job directory.
        Strictly preserves the current job status, proposal version, and approval state.

        Args:
            job_dir: Directory of the job where the style report will be saved.
            reference_path: Path to the reference video file.
            scene_threshold: Optional sensitivity override for scene cut detection.
            extract_keyframe_images: Whether to save visual thumbnails of detected cuts.
            output_filename: Optional filename under job_dir/style_reports/.
            keyframes_subfolder: Optional subfolder name under job_dir/style_reports/ for keyframes.

        Returns:
            The generated ReferenceStyleReport instance.
        """
        from core.style_engine import analyze_reference_video

        resolved_job = Path(job_dir).resolve()
        return analyze_reference_video(
            video_path=reference_path,
            job_dir=resolved_job,
            output_filename=output_filename,
            keyframes_subfolder=keyframes_subfolder,
            scene_threshold=scene_threshold,
            extract_keyframe_images=extract_keyframe_images,
        )

    @classmethod
    def combine_reference_reports(
        cls,
        report_paths: List[Union[str, Path]],
        job_dir: Optional[Union[str, Path]] = None,
        output_path: Optional[Union[str, Path]] = None,
    ) -> Any:
        """
        Load individual ReferenceStyleReport JSONs and build a CombinedReferenceProfile.
        Optionally persists the profile JSON to disk.
        """
        from core.style_engine import ReferenceStyleReport, build_combined_reference_profile

        reports: List[ReferenceStyleReport] = []
        resolved_paths: List[Path] = []
        for rp in report_paths:
            p = Path(rp).resolve()
            if not p.is_file():
                raise FileNotFoundError(f"Reference style report file not found: {p}")
            data = json.loads(p.read_text(encoding="utf-8"))
            reports.append(ReferenceStyleReport.model_validate(data))
            resolved_paths.append(p)

        combined = build_combined_reference_profile(reports, report_paths=resolved_paths)

        target_file = None
        if output_path:
            target_file = Path(output_path).resolve()
        elif job_dir:
            target_file = (Path(job_dir) / "style_reports" / "combined_reference_report.json").resolve()

        if target_file:
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text(combined.model_dump_json(indent=2), encoding="utf-8")

        return combined

    @classmethod
    def match_style_proposal(
        cls,
        job_dir: Union[str, Path],
        reference_report_paths: List[Union[str, Path]],
        generate_preview: bool = False,
        preview_filename: str = "style_match_preview_v1.mp4",
        overwrite_preview: bool = False,
    ) -> Tuple[Any, Optional[Path]]:
        """
        Evaluate current job edit plan against reference style reports,
        generate style match report, candidate plan, and optional preview without mutating job state.
        """
        from core.style_engine import (
            ReferenceStyleReport,
            generate_style_match_report,
            build_candidate_style_edit_plan,
            render_candidate_style_preview,
        )

        resolved_job = Path(job_dir).resolve()
        state_file = resolved_job / "job_state.json"
        if not state_file.is_file():
            raise FileNotFoundError(f"Job state not found at {state_file}")

        plan_file = resolved_job / "edit_plan.json"
        if not plan_file.is_file():
            raise FileNotFoundError(f"Edit plan not found at {plan_file}")

        from core.orchestrator.models import JobState
        from core.timeline.models import EditPlan

        state = JobState.model_validate_json(state_file.read_text(encoding="utf-8"))
        current_plan = EditPlan.model_validate_json(plan_file.read_text(encoding="utf-8"))

        reports: List[ReferenceStyleReport] = []
        resolved_reports: List[Path] = []
        for rp in reference_report_paths:
            p = Path(rp).resolve()
            if not p.is_file():
                raise FileNotFoundError(f"Reference style report file not found: {p}")
            reports.append(ReferenceStyleReport.model_validate_json(p.read_text(encoding="utf-8")))
            resolved_reports.append(p)

        report = generate_style_match_report(
            edit_plan=current_plan,
            reference_reports=reports,
            job_id=state.job_id,
            reference_report_paths=resolved_reports,
            source_file=Path(state.config.input_files[0]).name if state.config.input_files else None,
            proposal_version=state.proposal_version,
        )

        candidate_plan = build_candidate_style_edit_plan(current_plan, report.candidate_adjustments)
        candidate_plan_file = resolved_job / "style_reports" / "candidate_style_edit_plan.json"
        candidate_plan_file.parent.mkdir(parents=True, exist_ok=True)
        candidate_plan_file.write_text(candidate_plan.model_dump_json(indent=2), encoding="utf-8")

        rendered_preview: Optional[Path] = None
        if generate_preview:
            preview_dest = resolved_job / preview_filename
            rendered_preview = render_candidate_style_preview(
                candidate_plan=candidate_plan,
                output_path=preview_dest,
                overwrite=overwrite_preview,
            )
            # Update report model with preview path
            report = report.model_copy(update={"candidate_preview_path": str(rendered_preview)})

        # Save style match report JSON
        match_report_file = resolved_job / "style_reports" / "style_match_report.json"
        match_report_file.parent.mkdir(parents=True, exist_ok=True)
        match_report_file.write_text(report.model_dump_json(indent=2), encoding="utf-8")

        return report, rendered_preview

