"""
core.analyzer — Media Ingestion, Probing, and Proxy Subsystem
"""

from core.analyzer.audio_extractor import (
    AudioExtractionError,
    NoAudioStreamError,
    extract_audio_for_transcription,
)
from core.analyzer.models import (
    AudioExtractionResult,
    AudioStreamInfo,
    MediaMetadata,
    ProxyResult,
    ProxySettings,
    SegmentInfo,
    TranscriptionResult,
    TranscriptionSettings,
    VideoStreamInfo,
    WordInfo,
)
from core.analyzer.probing import (
    CorruptMediaError,
    MediaNotFoundError,
    MediaProbeError,
    MediaProbeTimeoutError,
    get_ffprobe_executable,
    parse_rational_rate,
    probe_media,
)
from core.analyzer.proxy_generator import (
    ProxyGenerationError,
    calculate_proxy_dimensions,
    generate_proxy,
    get_ffmpeg_executable,
)
from core.analyzer.scene_detector import (
    SceneDetectionError,
    detect_candidate_cuts,
    detect_scenes,
)
from core.analyzer.transcriber import (
    EmptyAudioError,
    Transcriber,
    TranscriberModelError,
    TranscriptionError,
    transcribe,
)

__all__ = [
    "AudioExtractionError",
    "AudioExtractionResult",
    "AudioStreamInfo",
    "CorruptMediaError",
    "EmptyAudioError",
    "MediaMetadata",
    "MediaNotFoundError",
    "MediaProbeError",
    "MediaProbeTimeoutError",
    "NoAudioStreamError",
    "ProxyGenerationError",
    "ProxyResult",
    "ProxySettings",
    "SceneDetectionError",
    "SegmentInfo",
    "Transcriber",
    "TranscriberModelError",
    "TranscriptionError",
    "TranscriptionResult",
    "TranscriptionSettings",
    "VideoStreamInfo",
    "WordInfo",
    "calculate_proxy_dimensions",
    "detect_candidate_cuts",
    "detect_scenes",
    "extract_audio_for_transcription",
    "generate_proxy",
    "get_ffmpeg_executable",
    "get_ffprobe_executable",
    "parse_rational_rate",
    "probe_media",
    "transcribe",
]
