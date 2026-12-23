"""
core.timeline.models — Canonical Timeline and Edit Decision Plan Models

Defines the single source of truth for editorial structure, clip ordering, audio tracks,
and kinetic caption cues. Uses seconds as the canonical internal time unit, enforces
finite/monotonic timestamp constraints, validates duration consistency, and supports
deterministic multi-track sequencing without mutating source media.
"""

import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

# Maximum allowed floating-point discrepancy between clip duration and (source_out - source_in)
DURATION_TOLERANCE_SECONDS: float = 0.005


def _validate_finite_non_negative(val: float, name: str) -> float:
    """Ensure a timestamp value is finite, not NaN, and >= 0.0."""
    if not math.isfinite(val) or math.isnan(val):
        raise ValueError(f"{name} must be a finite real number, got {val}")
    if val < 0.0:
        raise ValueError(f"{name} must be non-negative (>= 0.0), got {val}")
    return val


def _validate_finite_positive(val: float, name: str) -> float:
    """Ensure a duration value is finite, not NaN, and > 0.0."""
    if not math.isfinite(val) or math.isnan(val):
        raise ValueError(f"{name} must be a finite real number, got {val}")
    if val <= 0.0:
        raise ValueError(f"{name} must be strictly positive (> 0.0), got {val}")
    return val


class Resolution(BaseModel):
    """Horizontal and vertical frame dimensions in pixels."""
    model_config = ConfigDict(frozen=True)

    width: int = Field(gt=0, description="Frame width in pixels")
    height: int = Field(gt=0, description="Frame height in pixels")

    @computed_field
    @property
    def aspect_ratio(self) -> str:
        """Standard aspect ratio string (e.g. 9:16 or 16:9)."""
        gcd = math.gcd(self.width, self.height)
        return f"{self.width // gcd}:{self.height // gcd}"


class TimelineSettings(BaseModel):
    """Global timeline properties including frame rate, resolution, and time conversions."""
    model_config = ConfigDict(frozen=True)

    target_resolution: Resolution = Field(default_factory=lambda: Resolution(width=1080, height=1920))
    fps: float = Field(default=30.0, gt=0.0, description="Timeline playback frame rate")
    sample_rate_hz: int = Field(default=48000, gt=0, description="Master audio sample rate in Hz")

    @model_validator(mode="after")
    def validate_fps(self) -> "TimelineSettings":
        if not math.isfinite(self.fps) or math.isnan(self.fps) or self.fps <= 0.0:
            raise ValueError(f"fps must be a finite positive number, got {self.fps}")
        return self

    def seconds_to_frames(self, seconds: float) -> int:
        """
        Convert time in seconds to discrete frame count at the timeline frame rate.
        Formula: round(seconds * fps)
        """
        _validate_finite_non_negative(seconds, "seconds")
        return int(round(seconds * self.fps))

    def frames_to_seconds(self, frame: int) -> float:
        """
        Convert discrete frame index to time in seconds at the timeline frame rate.
        Formula: frame / fps
        """
        if frame < 0:
            raise ValueError(f"frame must be non-negative, got {frame}")
        return float(frame / self.fps)


class MediaReference(BaseModel):
    """Stable reference to an external multimedia file consumed by the timeline."""
    model_config = ConfigDict(frozen=True)

    media_id: str = Field(min_length=1, description="Unique identifier for the asset within the edit plan")
    file_path: Path = Field(description="Absolute or workspace-relative path to the media file")
    file_name: str = Field(description="Filename of the asset")
    duration_seconds: float = Field(gt=0.0, description="Total media duration in seconds")
    file_size_bytes: Optional[int] = Field(default=None, ge=0)
    has_video: bool = True
    has_audio: bool = True
    width: Optional[int] = Field(default=None, gt=0)
    height: Optional[int] = Field(default=None, gt=0)
    fps: Optional[float] = Field(default=None, gt=0.0)

    @model_validator(mode="after")
    def validate_duration(self) -> "MediaReference":
        _validate_finite_positive(self.duration_seconds, "duration_seconds")
        return self


class ClipPlan(BaseModel):
    """
    Placement of a video clip slice onto the timeline.
    Internal time units are strictly seconds.
    """
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, description="Unique identifier for this clip occurrence")
    media_id: str = Field(min_length=1, description="Reference to a registered MediaReference ID")
    source_in: float = Field(ge=0.0, description="Start point in the source media in seconds")
    source_out: float = Field(description="End point in the source media in seconds")
    timeline_start: float = Field(ge=0.0, description="Placement point on the timeline in seconds")
    duration: float = Field(gt=0.0, description="Duration on the timeline in seconds")
    track: str = Field(default="V1", min_length=1, description="Visual track identifier (e.g. V1, V2)")
    speed: float = Field(default=1.0, gt=0.0, description="Playback speed multiplier")
    rationale: Optional[str] = Field(default=None, description="Optional reasoning for this selection/cut")
    tags: List[str] = Field(default_factory=list, description="Descriptive metadata tags")

    @model_validator(mode="after")
    def validate_clip_timings(self) -> "ClipPlan":
        _validate_finite_non_negative(self.source_in, "source_in")
        _validate_finite_positive(self.source_out, "source_out")
        _validate_finite_non_negative(self.timeline_start, "timeline_start")
        _validate_finite_positive(self.duration, "duration")
        _validate_finite_positive(self.speed, "speed")

        if self.source_out <= self.source_in:
            raise ValueError(
                f"source_out ({self.source_out}s) must be strictly greater than source_in ({self.source_in}s)"
            )

        expected_duration = (self.source_out - self.source_in) / self.speed
        discrepancy = abs(self.duration - expected_duration)
        if discrepancy > DURATION_TOLERANCE_SECONDS:
            raise ValueError(
                f"Clip duration {self.duration:.4f}s contradicts source interval "
                f"[{self.source_in}s -> {self.source_out}s] at speed {self.speed} "
                f"(expected {expected_duration:.4f}s, discrepancy {discrepancy:.4f}s exceeds {DURATION_TOLERANCE_SECONDS}s)"
            )

        return self

    @computed_field
    @property
    def timeline_end(self) -> float:
        """Computed point on the timeline where this clip concludes (timeline_start + duration)."""
        return round(self.timeline_start + self.duration, 4)


class AudioFade(BaseModel):
    """Audio in/out crossfade envelope parameters in seconds."""
    model_config = ConfigDict(frozen=True)

    fade_in_seconds: float = Field(default=0.0, ge=0.0)
    fade_out_seconds: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def validate_fades(self) -> "AudioFade":
        _validate_finite_non_negative(self.fade_in_seconds, "fade_in_seconds")
        _validate_finite_non_negative(self.fade_out_seconds, "fade_out_seconds")
        return self


class AudioTrackPlan(BaseModel):
    """
    Placement of an audio slice or music bed onto an audio track.
    Time units are strictly seconds.
    """
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, description="Unique identifier for this audio clip")
    media_id: str = Field(min_length=1, description="Reference to a registered MediaReference ID")
    source_in: float = Field(ge=0.0, description="Start point in source audio in seconds")
    source_out: float = Field(description="End point in source audio in seconds")
    timeline_start: float = Field(ge=0.0, description="Placement point on the timeline in seconds")
    duration: float = Field(gt=0.0, description="Duration on the timeline in seconds")
    track: str = Field(default="A1", min_length=1, description="Audio track identifier (e.g. A1, A2, A3)")
    gain_db: float = Field(default=0.0, description="Volume adjustment in decibels")
    fade: Optional[AudioFade] = Field(default=None)
    ducking_envelope: Optional[Dict[str, Any]] = Field(default=None)

    @model_validator(mode="after")
    def validate_audio_timings(self) -> "AudioTrackPlan":
        _validate_finite_non_negative(self.source_in, "source_in")
        _validate_finite_positive(self.source_out, "source_out")
        _validate_finite_non_negative(self.timeline_start, "timeline_start")
        _validate_finite_positive(self.duration, "duration")

        if not math.isfinite(self.gain_db) or math.isnan(self.gain_db):
            raise ValueError(f"gain_db must be a finite number, got {self.gain_db}")

        if self.source_out <= self.source_in:
            raise ValueError(
                f"source_out ({self.source_out}s) must be strictly greater than source_in ({self.source_in}s)"
            )

        expected_duration = self.source_out - self.source_in
        discrepancy = abs(self.duration - expected_duration)
        if discrepancy > DURATION_TOLERANCE_SECONDS:
            raise ValueError(
                f"Audio duration {self.duration:.4f}s contradicts source interval "
                f"[{self.source_in}s -> {self.source_out}s] "
                f"(expected {expected_duration:.4f}s, discrepancy {discrepancy:.4f}s exceeds {DURATION_TOLERANCE_SECONDS}s)"
            )

        return self

    @computed_field
    @property
    def timeline_end(self) -> float:
        """Computed point on the timeline where this audio ends (timeline_start + duration)."""
        return round(self.timeline_start + self.duration, 4)


class WordCue(BaseModel):
    """Word-level timing and confidence within a subtitle/caption cue."""
    model_config = ConfigDict(frozen=True)

    word: str = Field(min_length=1, description="The transcribed word text")
    start: float = Field(ge=0.0, description="Word start time in seconds on the timeline")
    end: float = Field(ge=0.0, description="Word end time in seconds on the timeline")
    probability: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_word_timing(self) -> "WordCue":
        _validate_finite_non_negative(self.start, "start")
        _validate_finite_non_negative(self.end, "end")
        if self.end < self.start:
            raise ValueError(f"Word end ({self.end}s) must be >= start ({self.start}s)")
        if self.probability is not None:
            if not math.isfinite(self.probability) or math.isnan(self.probability):
                raise ValueError(f"probability must be finite, got {self.probability}")
        return self


class CaptionStyle(BaseModel):
    """Stylistic and layout metadata for on-screen typography."""
    model_config = ConfigDict(frozen=True)

    font_family: str = "Poppins-SemiBold"
    font_size_pt: int = Field(default=48, gt=0)
    primary_color: str = "#FFFFFF"
    highlight_color: str = "#FFFF00"
    outline_color: str = "#000000"
    outline_width_px: int = Field(default=3, ge=0)
    position: str = "bottom"  # bottom, center, top


class CaptionCue(BaseModel):
    """Synchronized subtitle/caption event positioned on the timeline."""
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, description="Unique identifier for the caption cue")
    timeline_start: float = Field(ge=0.0, description="Start timestamp on timeline in seconds")
    timeline_end: float = Field(description="End timestamp on timeline in seconds")
    text: str = Field(min_length=1, description="Full phrase or sentence text")
    words: List[WordCue] = Field(default_factory=list, description="Optional word-level cues")
    highlight_word: Optional[str] = Field(default=None, description="Optional focus keyword")
    style: Optional[CaptionStyle] = Field(default=None)

    @model_validator(mode="after")
    def validate_caption_timing(self) -> "CaptionCue":
        _validate_finite_non_negative(self.timeline_start, "timeline_start")
        _validate_finite_positive(self.timeline_end, "timeline_end")

        if self.timeline_end <= self.timeline_start:
            raise ValueError(
                f"timeline_end ({self.timeline_end}s) must be strictly greater than timeline_start ({self.timeline_start}s)"
            )

        return self

    @computed_field
    @property
    def duration(self) -> float:
        """Computed duration of the caption cue on the timeline in seconds."""
        return round(self.timeline_end - self.timeline_start, 4)


class CandidateCutPoint(BaseModel):
    """
    Suggested editorial cut boundary derived from media analysis.
    Clearly represents candidate suggestions, not committed edit decisions.
    """
    model_config = ConfigDict(frozen=True)

    timestamp_seconds: float = Field(ge=0.0, description="Timestamp in source media or timeline in seconds")
    source: str = Field(description="Source detector (e.g. scene_detection, speech_pause, audio_silence)")
    score: Optional[float] = Field(default=None, description="Optional confidence or priority score (0.0 - 1.0)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Diagnostic data from the detector")

    @model_validator(mode="after")
    def validate_candidate(self) -> "CandidateCutPoint":
        _validate_finite_non_negative(self.timestamp_seconds, "timestamp_seconds")
        if self.score is not None:
            if not math.isfinite(self.score) or math.isnan(self.score):
                raise ValueError(f"score must be a finite number, got {self.score}")
        return self


class OverlayTransition(BaseModel):
    """Transition animation for visual overlays."""
    model_config = ConfigDict(frozen=True)

    type: str = Field(default="fade", description="Transition type: 'fade', 'cut', 'slide'")
    duration_seconds: float = Field(default=0.30, ge=0.0, description="Duration of fade/transition in seconds")


class OverlayPosition(BaseModel):
    """Layout placement coordinates on the target canvas."""
    model_config = ConfigDict(frozen=True)

    x: str = Field(default="(W-w)/2", description="Horizontal position or FFmpeg expression")
    y: str = Field(default="240", description="Vertical position or FFmpeg expression")
    width: Optional[int] = Field(default=None, gt=0, description="Optional target width override")
    height: Optional[int] = Field(default=None, gt=0, description="Optional target height override")


class OverlayPlan(BaseModel):
    """
    Placement of an image, B-roll insert, picture-in-picture card, or motion graphic on the timeline.
    """
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, description="Unique identifier for this overlay event")
    source_path: Path = Field(description="Filesystem path to the visual asset (PNG, MP4, etc.)")
    timeline_start: float = Field(ge=0.0, description="Placement point on the timeline in seconds")
    duration: float = Field(gt=0.0, description="Visible duration on timeline in seconds")
    layer: int = Field(default=2, ge=2, le=10, description="Compositing Z-index (2 = B-roll/PiP, 3 = Callouts)")
    scale: float = Field(default=1.0, gt=0.0, description="Visual scale multiplier")
    opacity: float = Field(default=1.0, ge=0.0, le=1.0, description="Alpha opacity multiplier")
    position: OverlayPosition = Field(default_factory=OverlayPosition)
    transition: OverlayTransition = Field(default_factory=OverlayTransition)
    asset_title: str = Field(default="", description="Descriptive title of the asset")
    source_type: str = Field(default="procedural_render", description="Asset provenance (e.g. procedural_render, cc0_stock)")
    license: str = Field(default="Proprietary Studio Asset / CC0 Equivalent", description="Verifiable license specification")
    attribution: str = Field(default="AI Video Studio procedural graphics engine", description="Required attribution/credits")

    @computed_field
    @property
    def timeline_end(self) -> float:
        return round(self.timeline_start + self.duration, 4)


class EditPlan(BaseModel):
    """
    Canonical, deterministic Edit Decision Plan (Single Source of Truth).
    Describes the complete video assembly before rendering or timeline export.
    """
    model_config = ConfigDict(frozen=True)

    schema_version: str = Field(default="1.0.0", description="Semantic manifest schema version")
    plan_id: str = Field(min_length=1, description="Unique identifier for this edit plan")
    title: str = Field(default="Untitled Edit Plan")
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC creation timestamp"
    )
    settings: TimelineSettings = Field(default_factory=TimelineSettings)
    media_references: Dict[str, MediaReference] = Field(
        default_factory=dict,
        description="Lookup table of source multimedia assets indexed by media_id"
    )
    clips: List[ClipPlan] = Field(default_factory=list, description="Visual clips positioned on timeline")
    audio_tracks: List[AudioTrackPlan] = Field(default_factory=list, description="Audio elements on timeline")
    overlays: List[OverlayPlan] = Field(default_factory=list, description="Visual overlays, B-roll, and motion graphics")
    captions: List[CaptionCue] = Field(default_factory=list, description="Synchronized subtitles")
    candidate_cut_points: List[CandidateCutPoint] = Field(
        default_factory=list,
        description="Analysis-driven cut suggestions"
    )
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Arbitrary project-level metadata")

    @model_validator(mode="after")
    def validate_media_integrity(self) -> "EditPlan":
        # Validate that all referenced media_ids exist in media_references if media_references is populated
        if self.media_references:
            for clip in self.clips:
                if clip.media_id not in self.media_references:
                    raise ValueError(
                        f"Clip '{clip.id}' references unregistered media_id '{clip.media_id}'. "
                        f"Known IDs: {list(self.media_references.keys())}"
                    )
            for audio in self.audio_tracks:
                if audio.media_id not in self.media_references:
                    raise ValueError(
                        f"Audio '{audio.id}' references unregistered media_id '{audio.media_id}'. "
                        f"Known IDs: {list(self.media_references.keys())}"
                    )
        return self

    @computed_field
    @property
    def total_duration_seconds(self) -> float:
        """
        Total duration of the assembled timeline in seconds.
        Computed as the maximum timeline_end across all visual clips and audio tracks.
        """
        endpoints = [0.0]
        endpoints.extend(clip.timeline_end for clip in self.clips)
        endpoints.extend(audio.timeline_end for audio in self.audio_tracks)
        return round(max(endpoints), 4)

    @computed_field
    @property
    def total_duration_frames(self) -> int:
        """Total duration of the assembled timeline in frames at target frame rate."""
        return self.settings.seconds_to_frames(self.total_duration_seconds)

    def with_deterministic_order(self) -> "EditPlan":
        """
        Return a new EditPlan with deterministically sorted clips, audio tracks, and captions:
        - Clips sorted by (timeline_start, track, id)
        - Audio tracks sorted by (timeline_start, track, id)
        - Captions sorted by (timeline_start, id)
        - Candidate cut points sorted by (timestamp_seconds, source)
        """
        sorted_clips = sorted(self.clips, key=lambda c: (c.timeline_start, c.track, c.id))
        sorted_audio = sorted(self.audio_tracks, key=lambda a: (a.timeline_start, a.track, a.id))
        sorted_overlays = sorted(self.overlays, key=lambda o: (o.timeline_start, o.layer, o.id))
        sorted_captions = sorted(self.captions, key=lambda cp: (cp.timeline_start, cp.id))
        sorted_candidates = sorted(self.candidate_cut_points, key=lambda cp: (cp.timestamp_seconds, cp.source))

        return self.model_copy(
            update={
                "clips": sorted_clips,
                "audio_tracks": sorted_audio,
                "overlays": sorted_overlays,
                "captions": sorted_captions,
                "candidate_cut_points": sorted_candidates,
            }
        )
