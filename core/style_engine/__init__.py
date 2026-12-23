"""
core.style_engine — Editorial Style Extraction & Reference Video Analysis Engine
"""

from core.style_engine.analyzer import (
    ReferenceAnalysisError,
    ReferenceVideoAnalyzer,
    analyze_reference_video,
)
from core.style_engine.matcher import (
    StyleMatchingError,
    build_candidate_style_edit_plan,
    build_combined_reference_profile,
    compare_metrics,
    extract_source_edit_metrics,
    generate_style_match_report,
    propose_candidate_adjustments,
    render_candidate_style_preview,
)
from core.style_engine.models import (
    AggregatedAudioProfile,
    AggregatedPacingProfile,
    AggregatedVisualProfile,
    AudioMetrics,
    CandidateAdjustment,
    CombinedReferenceProfile,
    FramingVisualMetrics,
    InferredStyleTrait,
    MetricComparison,
    PacingMetrics,
    ReferenceMediaInfo,
    ReferenceStyleReport,
    SourceEditMetrics,
    StyleMatchReport,
    TimestampedObservation,
)

__all__ = [
    "ReferenceVideoAnalyzer",
    "analyze_reference_video",
    "ReferenceAnalysisError",
    "ReferenceStyleReport",
    "ReferenceMediaInfo",
    "PacingMetrics",
    "FramingVisualMetrics",
    "AudioMetrics",
    "InferredStyleTrait",
    "TimestampedObservation",
    "AggregatedPacingProfile",
    "AggregatedVisualProfile",
    "AggregatedAudioProfile",
    "CombinedReferenceProfile",
    "SourceEditMetrics",
    "MetricComparison",
    "CandidateAdjustment",
    "StyleMatchReport",
    "StyleMatchingError",
    "build_combined_reference_profile",
    "extract_source_edit_metrics",
    "compare_metrics",
    "propose_candidate_adjustments",
    "generate_style_match_report",
    "build_candidate_style_edit_plan",
    "render_candidate_style_preview",
]
