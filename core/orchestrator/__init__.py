"""
core.orchestrator — Workflow Orchestration & Mandatory User Approval Gate

Orchestrates media probing, proxy generation, speech transcription, scene detection,
edit plan proposal synthesis, and export dispatch. Strictly enforces mandatory approval
gates before final video render or timeline export.
"""

from core.orchestrator.dispatcher import ExportDispatcher, ExportResult
from core.orchestrator.engine import (
    PipelineOrchestrator,
    build_review_package,
    load_job_state,
    save_job_state,
)
from core.orchestrator.exceptions import (
    ApprovalInvalidatedError,
    ApprovalRequiredError,
    ExportDispatchError,
    InvalidStateTransitionError,
    JobCancelledError,
    OrchestratorError,
    UnsupportedExportTargetError,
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

__all__ = [
    # Engine & Models
    "CandidateCutSummary",
    "CaptionSummary",
    "ClipSummary",
    "ExportDispatcher",
    "ExportResult",
    "ExportTarget",
    "JobConfig",
    "JobState",
    "JobStatus",
    "PipelineOrchestrator",
    "ReviewPackage",
    "build_review_package",
    "load_job_state",
    "save_job_state",
    # Exceptions
    "ApprovalInvalidatedError",
    "ApprovalRequiredError",
    "ExportDispatchError",
    "InvalidStateTransitionError",
    "JobCancelledError",
    "OrchestratorError",
    "UnsupportedExportTargetError",
]
