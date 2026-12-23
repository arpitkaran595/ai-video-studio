"""
core.orchestrator.models — Data Models for Orchestration, Review Packages & Job State

Defines immutable Pydantic models tracking job configuration, analysis deliverables,
review packages, explicit approval state, and export records.
"""

from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from core.analyzer.models import MediaMetadata, ProxySettings, TranscriptionSettings
from core.timeline.models import Resolution


class JobStatus(str, Enum):
    """Explicit lifecycle states for video processing jobs."""
    CREATED = "CREATED"
    ANALYZING = "ANALYZING"
    PROPOSAL_READY = "PROPOSAL_READY"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    RENDERING = "RENDERING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class ExportTarget(str, Enum):
    """Supported export target destinations."""
    FFMPEG = "ffmpeg"
    FCP7_XML = "fcp7_xml"
    REMOTION = "remotion"


class JobConfig(BaseModel):
    """User-supplied configuration parameters for an orchestration job."""
    model_config = ConfigDict(frozen=True)

    job_id: str = Field(min_length=1, description="Unique identifier for this orchestration job")
    job_dir: Path = Field(description="Directory where job state and artifacts are stored")
    input_files: List[Path] = Field(min_length=1, description="Explicit user-selected input media files")
    generate_proxies: bool = Field(default=False, description="Whether to generate lightweight editing proxies")
    run_transcription: bool = Field(default=True, description="Whether to run speech-to-text transcription")
    run_scene_detection: bool = Field(default=True, description="Whether to run visual scene cut detection")
    scene_threshold: Optional[float] = Field(
        default=None,
        gt=0.0,
        description="Optional sensitivity threshold for PySceneDetect ContentDetector (default: 27.0)",
    )
    target_resolution: Resolution = Field(default_factory=lambda: Resolution(width=1080, height=1920))
    target_fps: float = Field(default=30.0, gt=0.0, description="Target playback frame rate")
    export_target: Optional[ExportTarget] = Field(default=None, description="Optional predetermined export target")
    style_id: str = Field(default="default_vertical", description="Configurable template/style identifier")
    transcription_settings: Optional[TranscriptionSettings] = None
    proxy_settings: Optional[ProxySettings] = None


class ClipSummary(BaseModel):
    """High-level summary of an individual clip placed in the edit plan."""
    model_config = ConfigDict(frozen=True)

    id: str
    media_id: str
    source_in: float
    source_out: float
    timeline_start: float
    duration: float
    track: str = "V1"
    rationale: Optional[str] = None


class CaptionSummary(BaseModel):
    """High-level summary of an individual caption cue in the edit plan."""
    model_config = ConfigDict(frozen=True)

    id: str
    timeline_start: float
    timeline_end: float
    duration: float
    text: str
    word_count: int


class CandidateCutSummary(BaseModel):
    """Summary of an analysis-driven cut point candidate."""
    model_config = ConfigDict(frozen=True)

    timestamp_seconds: float
    source: str
    score: Optional[float] = None
    reason: Optional[str] = None


class ReviewPackage(BaseModel):
    """
    Structured editorial review deliverable presented to the user before approval.
    Contains proposed cut timings, captions, duration, aspect ratio, and explicit notices.
    """
    model_config = ConfigDict(frozen=True)

    proposal_version: int = Field(ge=1, description="Monotonically increasing version of the proposed cut plan")
    plan_id: str = Field(description="Referenced EditPlan plan_id")
    total_duration_seconds: float = Field(ge=0.0)
    total_duration_frames: int = Field(ge=0)
    aspect_ratio: str
    resolution: Resolution
    fps: float
    clip_count: int
    clips_summary: List[ClipSummary] = Field(default_factory=list)
    caption_count: int
    captions_summary: List[CaptionSummary] = Field(default_factory=list)
    candidate_cut_count: int = 0
    candidate_cuts_summary: List[CandidateCutSummary] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    available_preview_options: List[str] = Field(default_factory=list)
    capabilities_notice: str = Field(
        default=(
            "Notice: Automated reference-video style matching is not currently implemented. "
            "Proposal uses configured vertical template and sequential cuts. "
            "All cuts and styles require explicit user review."
        )
    )


class JobState(BaseModel):
    """Full persistent state record for an orchestration job."""
    model_config = ConfigDict(frozen=True)

    job_id: str
    status: JobStatus = JobStatus.CREATED
    config: JobConfig
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    proposal_version: int = 0
    approved_proposal_version: Optional[int] = None
    approved_at: Optional[str] = None
    approved_by: Optional[str] = None
    rejection_reason: Optional[str] = None
    cancellation_reason: Optional[str] = None
    error_message: Optional[str] = None
    probed_media: Dict[str, MediaMetadata] = Field(default_factory=dict)
    proxy_paths: Dict[str, Path] = Field(default_factory=dict)
    edit_plan_path: Optional[Path] = None
    review_package: Optional[ReviewPackage] = None
    export_artifacts: Dict[str, Path] = Field(default_factory=dict)
