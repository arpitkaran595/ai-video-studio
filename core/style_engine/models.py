"""
core.style_engine.models — Pydantic Data Models for Reference Video Style Analysis

Defines structured, strongly typed data contracts for reference video inspection,
strictly separating objective physical measurements from inferred editorial style labels.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
from pydantic import BaseModel, ConfigDict, Field


class ReferenceMediaInfo(BaseModel):
    """Objective container and stream metadata for a reference video file."""
    model_config = ConfigDict(frozen=True)

    file_path: Path = Field(description="Absolute path to the reference video file")
    file_name: str = Field(description="Base file name of the reference video")
    file_size_bytes: int = Field(description="Size in bytes on disk")
    duration_seconds: float = Field(ge=0.0, description="Duration in seconds from container/stream metadata")
    width: int = Field(gt=0, description="Pixel width of primary video stream")
    height: int = Field(gt=0, description="Pixel height of primary video stream")
    aspect_ratio: str = Field(description="Display aspect ratio (e.g. '9:16', '16:9', '1:1')")
    fps: float = Field(gt=0.0, description="Decoded frames per second")
    frame_rate_rational: Optional[str] = Field(default=None, description="Exact rational frame rate (e.g. '30000/1001')")
    container_format: str = Field(description="Container format string from FFprobe")
    video_codec: Optional[str] = Field(default=None, description="Video stream codec identifier")
    has_audio: bool = Field(description="True if at least one audio stream is present")
    audio_codec: Optional[str] = Field(default=None, description="Audio codec identifier if audio is present")
    audio_sample_rate: Optional[int] = Field(default=None, description="Audio sample rate in Hz")
    audio_channels: Optional[int] = Field(default=None, description="Audio channel count")


class PacingMetrics(BaseModel):
    """Objective measurements of cut frequency, shot boundaries, and editorial pacing."""
    model_config = ConfigDict(frozen=True)

    shot_count: int = Field(ge=1, description="Total number of discrete shots identified")
    scene_cut_timestamps: List[float] = Field(default_factory=list, description="Timestamps in seconds of detected cuts")
    shot_lengths: List[float] = Field(default_factory=list, description="Duration of each shot in seconds")
    avg_shot_length_seconds: float = Field(ge=0.0, description="Average Shot Length (ASL) / mean duration")
    median_shot_length_seconds: float = Field(ge=0.0, description="Median shot duration in seconds")
    min_shot_length_seconds: float = Field(ge=0.0, description="Shortest shot duration in seconds")
    max_shot_length_seconds: float = Field(ge=0.0, description="Longest shot duration in seconds")
    std_shot_length_seconds: float = Field(ge=0.0, description="Standard deviation of shot durations")
    cut_frequency_cpm: float = Field(ge=0.0, description="Cut density in cuts per minute")
    cut_frequency_cps: float = Field(ge=0.0, description="Cut density in cuts per second")


class FramingVisualMetrics(BaseModel):
    """Objective visual and framing measurements sampled across the reference video."""
    model_config = ConfigDict(frozen=True)

    orientation: str = Field(description="'portrait', 'landscape', or 'square'")
    resolution_class: str = Field(description="Human-readable classification, e.g. 'Vertical HD (1080x1920)'")
    sampled_frames_count: int = Field(ge=0, description="Number of visual frames sampled for motion and luminance")
    mean_brightness: float = Field(ge=0.0, le=255.0, description="Average 8-bit grayscale pixel luminance")
    mean_contrast: float = Field(ge=0.0, description="Average standard deviation of luminance across sampled frames")
    mean_inter_frame_difference_pct: float = Field(ge=0.0, le=100.0, description="Mean pixel difference between sampled frames")
    max_inter_frame_difference_pct: float = Field(ge=0.0, le=100.0, description="Peak pixel difference between sampled frames")
    high_motion_frame_ratio: float = Field(ge=0.0, le=1.0, description="Proportion of sampled intervals with high visual delta")


class AudioMetrics(BaseModel):
    """Objective audio loudness and dynamic measurements."""
    model_config = ConfigDict(frozen=True)

    has_audio: bool = Field(description="True if reference file contains an audio stream")
    mean_volume_db: Optional[float] = Field(default=None, description="Mean volume in dBFS via FFmpeg volumedetect")
    max_volume_db: Optional[float] = Field(default=None, description="Max volume peak in dBFS via FFmpeg volumedetect")
    integrated_loudness_lufs: Optional[float] = Field(default=None, description="Integrated loudness in LUFS via EBU R128")
    loudness_range_lu: Optional[float] = Field(default=None, description="Loudness range in LU via EBU R128")
    dynamic_range_db: Optional[float] = Field(default=None, description="Estimated dynamic range: (max_volume - mean_volume)")
    speech_music_presence: str = Field(description="Broad audio activity state (e.g. 'audio_present_dynamic', 'no_audio')")
    audio_summary: str = Field(description="Factual, human-readable audio summary with explicit methodology notes")


class TimestampedObservation(BaseModel):
    """Individual timestamped editorial or visual event observed in the reference media."""
    model_config = ConfigDict(frozen=True)

    timestamp_seconds: float = Field(ge=0.0, description="Timestamp of the event in seconds")
    event_type: str = Field(description="'scene_cut', 'visual_spike', 'framing_note', 'audio_note'")
    description: str = Field(description="Descriptive observation grounded strictly in measured evidence")
    confidence: float = Field(ge=0.0, le=1.0, default=1.0, description="Confidence score for this observation")


class InferredStyleTrait(BaseModel):
    """An editorial style trait inferred from objective measurements, with evidence and confidence."""
    model_config = ConfigDict(frozen=True)

    trait_name: str = Field(description="Name of the inferred style dimension (e.g. 'pacing_style')")
    value: str = Field(description="Inferred classification or descriptor")
    evidence: str = Field(description="Explicit physical measurements supporting this inference")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score (0.0 to 1.0) based on sample depth")


class ReferenceStyleReport(BaseModel):
    """
    Comprehensive, structured style report extracted from a reference video.
    Strictly separates physical measurements from inferred traits and records explicit limitations.
    """
    model_config = ConfigDict(frozen=True)

    schema_version: str = Field(default="1.0.0", description="Schema version of the style report")
    analyzed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC timestamp of analysis",
    )
    media_info: ReferenceMediaInfo
    pacing: PacingMetrics
    visual_and_framing: FramingVisualMetrics
    audio: AudioMetrics
    inferred_traits: Dict[str, InferredStyleTrait] = Field(
        default_factory=dict,
        description="Heuristic style classifications tagged with mathematical evidence and confidence",
    )
    timestamped_observations: List[TimestampedObservation] = Field(
        default_factory=list,
        description="Chronological list of cut points and visual events",
    )
    limitations: List[str] = Field(
        default_factory=list,
        description="Explicit boundaries and capabilities not implemented or claimed in this phase",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Non-fatal warnings or anomalies encountered during inspection",
    )


class AggregatedPacingProfile(BaseModel):
    """Aggregated pacing metrics across analyzed reference videos."""
    model_config = ConfigDict(frozen=True)

    mean_asl_seconds: float = Field(description="Arithmetic mean of Average Shot Length across references")
    median_asl_seconds: float = Field(description="Median of Average Shot Length across references")
    asl_min_seconds: float = Field(description="Shortest ASL among analyzed references")
    asl_max_seconds: float = Field(description="Longest ASL among analyzed references")
    mean_cut_frequency_cpm: float = Field(description="Mean cuts per minute across references")
    cut_frequency_min_cpm: float = Field(description="Minimum cuts per minute across references")
    cut_frequency_max_cpm: float = Field(description="Maximum cuts per minute across references")
    shortest_shot_observed_seconds: float = Field(description="Absolute shortest individual shot across all references")
    longest_shot_observed_seconds: float = Field(description="Absolute longest individual shot across all references")
    target_asl_range_seconds: List[float] = Field(description="[min_target, max_target] suggested ASL window")
    recommended_max_shot_length_seconds: float = Field(description="Suggested upper threshold for individual shot durations")
    fastest_reference_name: str = Field(description="Filename of the fastest-paced reference")
    slowest_reference_name: str = Field(description="Filename of the slowest-paced reference")
    shot_distribution_summary: Dict[str, float] = Field(
        default_factory=dict,
        description="Percentage of shots in duration bins (e.g. '< 2.0s', '2.0-5.0s', '> 5.0s')"
    )


class AggregatedVisualProfile(BaseModel):
    """Aggregated visual characteristics across analyzed reference videos."""
    model_config = ConfigDict(frozen=True)

    common_orientation: str = Field(description="Primary orientation ('portrait', 'landscape', or 'mixed')")
    common_resolution_class: str = Field(description="Predominant resolution classification")
    mean_brightness: float = Field(description="Average 8-bit grayscale pixel luminance")
    mean_contrast: float = Field(description="Average contrast standard deviation")
    mean_motion_delta_pct: float = Field(description="Average inter-frame pixel difference percentage")
    high_motion_ratio_mean: float = Field(description="Average proportion of high-motion frames")


class AggregatedAudioProfile(BaseModel):
    """Aggregated audio measurements across analyzed reference videos."""
    model_config = ConfigDict(frozen=True)

    has_audio_all: bool = Field(description="True if all references contain audio streams")
    mean_volume_db: Optional[float] = Field(default=None, description="Average mean volume in dBFS")
    mean_max_volume_db: Optional[float] = Field(default=None, description="Average peak volume in dBFS")
    mean_integrated_loudness_lufs: Optional[float] = Field(default=None, description="Average integrated loudness in LUFS")
    loudness_lufs_range: Optional[List[float]] = Field(default=None, description="[min_lufs, max_lufs] across references")
    mean_dynamic_range_db: Optional[float] = Field(default=None, description="Average dynamic range in dB")
    audio_summary: str = Field(description="Human-readable synthesis of reference audio profiles and limitations")


class CombinedReferenceProfile(BaseModel):
    """
    Combined reference profile aggregating objective measurements and comparative patterns
    across multiple analyzed reference videos.
    """
    model_config = ConfigDict(frozen=True)

    schema_version: str = Field(default="1.0.0", description="Schema version of combined reference profile")
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC timestamp of aggregation",
    )
    reference_count: int = Field(ge=1, description="Number of reference videos analyzed")
    reference_files: List[str] = Field(description="List of reference video filenames")
    reference_report_paths: List[str] = Field(description="List of paths to individual reference style reports")
    aggregation_methodology: str = Field(description="Transparent mathematical description of aggregation rules")
    pacing: AggregatedPacingProfile
    visual: AggregatedVisualProfile
    audio: AggregatedAudioProfile
    shared_characteristics: List[str] = Field(description="Measurable properties shared by all references")
    meaningful_differences: List[str] = Field(description="Notable measured contrasts between references")
    fastest_paced_reference: str = Field(description="Explicit identification and rationale for fastest reference")
    pacing_patterns: str = Field(description="Common and differing shot-length patterns across references")
    limitations: List[str] = Field(default_factory=list, description="Explicit measurement limitations")
    warnings: List[str] = Field(default_factory=list, description="Non-fatal warnings or data caveats")


class SourceEditMetrics(BaseModel):
    """Objective measurements of the source edit plan under evaluation."""
    model_config = ConfigDict(frozen=True)

    source_file: str = Field(description="Filename or path of primary source video")
    proposal_version: int = Field(description="Proposal version evaluated")
    total_duration_seconds: float = Field(description="Total timeline duration in seconds")
    clip_count: int = Field(description="Number of clips currently in the timeline")
    avg_shot_length_seconds: float = Field(description="Average Shot Length (ASL) of the current edit")
    median_shot_length_seconds: float = Field(description="Median shot length of the current edit")
    min_shot_length_seconds: float = Field(description="Shortest clip duration in seconds")
    max_shot_length_seconds: float = Field(description="Longest clip duration in seconds")
    cut_frequency_cpm: float = Field(description="Current cut frequency in cuts per minute")
    long_shots_count: int = Field(description="Number of clips exceeding the recommended threshold")
    resolution: str = Field(description="Current timeline resolution (e.g. '1080x1920')")
    orientation: str = Field(description="Current timeline orientation ('portrait', 'landscape')")
    fps: float = Field(description="Timeline frame rate")


class MetricComparison(BaseModel):
    """Direct comparison between source edit metric and reference target."""
    model_config = ConfigDict(frozen=True)

    metric_name: str = Field(description="Name of metric being compared (e.g. 'Average Shot Length (ASL)')")
    source_value: Union[float, int, str, None] = Field(description="Measured value from the source edit")
    reference_target_or_range: Union[float, int, str, List[float], None] = Field(description="Reference value or range")
    difference_description: str = Field(description="Human-readable description of the difference")
    direction: str = Field(description="Direction of variance (e.g. 'source_slower', 'source_longer', 'aligned', 'source_faster')")
    significance: str = Field(description="Significance level: 'high', 'moderate', 'low', 'aligned'")


class CandidateAdjustment(BaseModel):
    """A safe, reviewable candidate editing adjustment proposed to align with reference pacing."""
    model_config = ConfigDict(frozen=True)

    adjustment_id: str = Field(description="Unique identifier for this adjustment")
    adjustment_type: str = Field(description="Type of adjustment (e.g. 'split_long_shot', 'visual_jump_cut')")
    clip_id: str = Field(description="ID of the clip being modified")
    source_timestamp: float = Field(description="Exact cut/adjustment timestamp in source time (seconds)")
    timeline_timestamp: float = Field(description="Exact cut/adjustment timestamp in timeline time (seconds)")
    rationale: str = Field(description="Editorial justification grounded in dialogue and reference metrics")
    evidence: str = Field(description="Underlying measurements supporting this recommendation")
    expected_impact: str = Field(description="Anticipated effect on pacing, shot duration, and continuity")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score based on pause length and speech boundaries")
    preserves_dialogue: bool = Field(default=True, description="Explicit confirmation that speech words are not cut")
    preserves_breath_margins: bool = Field(default=True, description="Explicit confirmation that breath margins are respected")
    applied_in_candidate_preview: bool = Field(default=False, description="Whether this edit was included in candidate preview")


class StyleMatchReport(BaseModel):
    """
    Comprehensive style matching report comparing source edit with reference videos
    and proposing evidence-backed candidate adjustments.
    """
    model_config = ConfigDict(frozen=True)

    schema_version: str = Field(default="1.0.0", description="Schema version of style match report")
    generated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC timestamp of report generation",
    )
    job_id: str = Field(description="Target job identifier")
    source_file: str = Field(description="Target source video file analyzed")
    reference_profile: CombinedReferenceProfile
    source_metrics: SourceEditMetrics
    metric_comparisons: List[MetricComparison] = Field(default_factory=list)
    candidate_adjustments: List[CandidateAdjustment] = Field(default_factory=list)
    unsupported_or_deferred_features: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    candidate_preview_path: Optional[str] = Field(default=None, description="Path to rendered candidate preview MP4 if generated")
