"""
core.orchestrator.dispatcher — Multi-Target Export Dispatcher & Feature Safeguards

Dispatches an approved EditPlan to one of the verified exporter engines:
1. Final Cut Pro 7 XML (for Adobe Premiere Pro 2025 sequence import)
2. Remotion Manifest (for web_studio motion graphics & kinetic typography)
3. Direct FFmpeg Filtergraph (for fast single-pass CPU MP4 sequential cut delivery)

Enforces unsupported feature checks, collision guards, and explicit destination mapping.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from core.exporters.fcp7_xml_builder import export_fcp7_xml
from core.exporters.ffmpeg_builder import (
    RenderOutputExistsError,
    UnsupportedFeatureError,
    render_ffmpeg_mp4,
)
from core.exporters.remotion_manifest_builder import export_remotion_manifest
from core.orchestrator.exceptions import (
    ExportDispatchError,
    UnsupportedExportTargetError,
)
from core.orchestrator.models import ExportTarget
from core.timeline.models import EditPlan


class ExportResult(BaseModel):
    """Deliverable metadata produced by an export dispatch execution."""
    model_config = ConfigDict(frozen=True)

    target: ExportTarget
    output_path: Path
    warnings: List[str] = Field(default_factory=list)
    details: Dict[str, Any] = Field(default_factory=dict)


class ExportDispatcher:
    """Dispatches EditPlans to concrete exporters with explicit capability validation."""

    @classmethod
    def validate_export_compatibility(
        cls,
        plan: EditPlan,
        target: ExportTarget,
        strict: bool = False,
    ) -> List[str]:
        """
        Validate plan features against target exporter capabilities.

        Args:
            plan: The canonical EditPlan to export.
            target: The desired export destination.
            strict: If True, raises UnsupportedFeatureError on unhandled features.

        Returns:
            List of warning strings explaining feature translation notes.

        Raises:
            UnsupportedExportTargetError: If the target is not recognized.
            UnsupportedFeatureError: In strict mode when unsupported features are present.
        """
        if not isinstance(target, ExportTarget):
            raise UnsupportedExportTargetError(f"Unsupported export target: {target}")

        warnings: List[str] = []

        if target == ExportTarget.FFMPEG:
            # Check FFmpeg exporter capabilities
            if plan.captions:
                msg = f"FFmpeg sequential exporter does not render kinetic captions ({len(plan.captions)} cues ignored). Use Remotion for captions."
                warnings.append(msg)
                if strict:
                    raise UnsupportedFeatureError("UNSUPPORTED_CAPTIONS", msg)

            v_tracks = {c.track for c in plan.clips}
            if len(v_tracks) > 1 or any(t != "V1" for t in v_tracks):
                msg = f"FFmpeg sequential exporter only renders track V1. Non-V1 tracks found: {sorted(v_tracks)}."
                warnings.append(msg)
                if strict:
                    raise UnsupportedFeatureError("MULTI_TRACK_VIDEO_IGNORED", msg)

            if len(plan.audio_tracks) > 0:
                msg = f"FFmpeg sequential exporter ignores dedicated audio tracks ({len(plan.audio_tracks)} tracks). It only maps source clip audio."
                warnings.append(msg)
                if strict:
                    raise UnsupportedFeatureError("UNSUPPORTED_AUDIO_TRACKS", msg)

        elif target == ExportTarget.FCP7_XML:
            if plan.captions:
                warnings.append(
                    f"FCP7 XML interchange format does not represent kinetic typography ({len(plan.captions)} captions). Captions must be rendered via Remotion overlay."
                )

        elif target == ExportTarget.REMOTION:
            if plan.clips:
                warnings.append(
                    f"Remotion VerticalPromo composition currently renders motion-graphics typography and overlays. Raw video cuts ({len(plan.clips)} clips) are not composited in this template."
                )

        return warnings

    @classmethod
    def dispatch(
        cls,
        plan: EditPlan,
        target: ExportTarget,
        output_path: Path,
        overwrite: bool = False,
        strict: bool = False,
    ) -> ExportResult:
        """
        Dispatch an EditPlan to the specified export engine.

        Args:
            plan: Validated canonical EditPlan.
            target: Export target destination (FFmpeg, FCP7 XML, Remotion).
            output_path: Destination path for the exported file.
            overwrite: Whether to overwrite existing destination files.
            strict: Enforce strict mode for unsupported feature validation.

        Returns:
            ExportResult with output path, warnings, and target-specific metrics.

        Raises:
            RenderOutputExistsError: If output exists and overwrite is False.
            ExportDispatchError: On exporter failure.
            UnsupportedExportTargetError: If target is invalid.
        """
        path = Path(output_path).resolve()

        if path.exists() and not overwrite:
            raise RenderOutputExistsError(f"Export target file already exists on disk: {path}")

        path.parent.mkdir(parents=True, exist_ok=True)

        compatibility_warnings = cls.validate_export_compatibility(
            plan=plan,
            target=target,
            strict=strict,
        )

        try:
            if target == ExportTarget.FCP7_XML:
                res = export_fcp7_xml(plan, path)
                all_warnings = [w.message for w in res.warnings] + compatibility_warnings
                return ExportResult(
                    target=target,
                    output_path=res.xml_path,
                    warnings=all_warnings,
                    details={
                        "total_duration_frames": res.total_duration_frames,
                        "total_duration_seconds": res.total_duration_seconds,
                    },
                )

            elif target == ExportTarget.REMOTION:
                res = export_remotion_manifest(plan, path)
                all_warnings = [w.message for w in res.warnings] + compatibility_warnings
                return ExportResult(
                    target=target,
                    output_path=res.manifest_path,
                    warnings=all_warnings,
                    details={
                        "duration_frames": res.duration_frames,
                        "duration_seconds": res.duration_seconds,
                    },
                )

            elif target == ExportTarget.FFMPEG:
                res = render_ffmpeg_mp4(plan, path, overwrite=overwrite, strict=strict)
                all_warnings = [w.message for w in res.warnings] + compatibility_warnings
                return ExportResult(
                    target=target,
                    output_path=res.output_path,
                    warnings=all_warnings,
                    details={
                        "duration_seconds": res.duration_seconds,
                        "fps": res.fps,
                    },
                )

            else:
                raise UnsupportedExportTargetError(f"Unsupported export target: {target}")

        except Exception as exc:
            if isinstance(exc, (RenderOutputExistsError, UnsupportedFeatureError)):
                raise
            raise ExportDispatchError(f"Failed exporting to {target.value}: {exc}") from exc
