"""
core.exporters — Media and Timeline Export Adapters

Provides export pipelines to transform the canonical EditPlan into external targets:
- Final Cut Pro 7 XML (xmeml version="4") for Adobe Premiere Pro 2025.
- Remotion Motion Graphics JSON Manifest for web_studio/.
- Direct FFmpeg Multi-Threaded CPU MP4 Renderer.
"""

from core.exporters.fcp7_xml_builder import (
    ExportMediaNotFoundError,
    ExportValidationError,
    FCP7ExportError,
    FCP7ExportResult,
    FCP7ExportWarning,
    FCP7XMLBuilder,
    build_fcp7_xml,
    export_fcp7_xml,
    format_fcp7_pathurl,
    get_fcp7_rate_info,
)
from core.exporters.ffmpeg_builder import (
    FFmpegBuilder,
    FFmpegExportError,
    FFmpegRenderPlan,
    FFmpegRenderResult,
    FFmpegRenderWarning,
    InvalidTimeRangeError,
    MissingMediaError,
    RenderExecutionError,
    RenderOutputExistsError,
    UnsupportedFeatureError,
    plan_ffmpeg_render,
    render_ffmpeg_mp4,
)
from core.exporters.remotion_manifest_builder import (
    RemotionAudioItem,
    RemotionCaptionCue,
    RemotionCaptionStyle,
    RemotionClipItem,
    RemotionCompositionSettings,
    RemotionExportError,
    RemotionExportResult,
    RemotionExportWarning,
    RemotionManifest,
    RemotionManifestBuilder,
    RemotionMediaNotFoundError,
    RemotionMediaReference,
    RemotionValidationError,
    RemotionWordCue,
    build_remotion_manifest,
    export_remotion_manifest,
    seconds_to_frames,
)

__all__ = [
    # FCP7 XML Exporter
    "ExportMediaNotFoundError",
    "ExportValidationError",
    "FCP7ExportError",
    "FCP7ExportResult",
    "FCP7ExportWarning",
    "FCP7XMLBuilder",
    "build_fcp7_xml",
    "export_fcp7_xml",
    "format_fcp7_pathurl",
    "get_fcp7_rate_info",
    # Remotion Manifest Exporter
    "RemotionAudioItem",
    "RemotionCaptionCue",
    "RemotionCaptionStyle",
    "RemotionClipItem",
    "RemotionCompositionSettings",
    "RemotionExportError",
    "RemotionExportResult",
    "RemotionExportWarning",
    "RemotionManifest",
    "RemotionManifestBuilder",
    "RemotionMediaNotFoundError",
    "RemotionMediaReference",
    "RemotionValidationError",
    "RemotionWordCue",
    "build_remotion_manifest",
    "export_remotion_manifest",
    "seconds_to_frames",
    # FFmpeg MP4 Exporter
    "FFmpegBuilder",
    "FFmpegExportError",
    "FFmpegRenderPlan",
    "FFmpegRenderResult",
    "FFmpegRenderWarning",
    "InvalidTimeRangeError",
    "MissingMediaError",
    "RenderExecutionError",
    "RenderOutputExistsError",
    "UnsupportedFeatureError",
    "plan_ffmpeg_render",
    "render_ffmpeg_mp4",
]
