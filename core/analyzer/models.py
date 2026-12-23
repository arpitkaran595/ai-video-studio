"""
core.analyzer.models — Pydantic Data Models for Media Probing, Proxies, and Audio Extraction

Provides strongly typed, validated models representing multimedia files, streams,
proxy generation results, and audio extraction deliverables.
"""

from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, computed_field


class VideoStreamInfo(BaseModel):
    """Structured metadata for a single video stream within a media container."""
    model_config = ConfigDict(frozen=True)

    index: int
    codec_name: str
    codec_long_name: Optional[str] = None
    profile: Optional[str] = None
    width: int
    height: int
    aspect_ratio: Optional[str] = None
    sample_aspect_ratio: Optional[str] = None
    pixel_format: Optional[str] = None
    fps: float
    frame_rate_rational: Optional[str] = None
    duration_seconds: Optional[float] = None
    frame_count: Optional[int] = None
    bit_rate: Optional[int] = None

    @computed_field
    @property
    def is_portrait(self) -> bool:
        """True if height is strictly greater than width."""
        return self.height > self.width

    @computed_field
    @property
    def is_landscape(self) -> bool:
        """True if width is greater than or equal to height."""
        return self.width >= self.height


class AudioStreamInfo(BaseModel):
    """Structured metadata for a single audio stream within a media container."""
    model_config = ConfigDict(frozen=True)

    index: int
    codec_name: str
    codec_long_name: Optional[str] = None
    profile: Optional[str] = None
    sample_rate: int
    channels: int
    channel_layout: Optional[str] = None
    duration_seconds: Optional[float] = None
    bit_rate: Optional[int] = None


class MediaMetadata(BaseModel):
    """Comprehensive validated metadata for a multimedia file."""
    model_config = ConfigDict(frozen=True)

    file_path: Path
    file_name: str
    file_size_bytes: int
    container_format: str
    container_long_name: Optional[str] = None
    duration_seconds: Optional[float] = None
    overall_bit_rate: Optional[int] = None
    video_streams: List[VideoStreamInfo] = Field(default_factory=list)
    audio_streams: List[AudioStreamInfo] = Field(default_factory=list)

    @computed_field
    @property
    def has_video(self) -> bool:
        """True if at least one video stream is present."""
        return len(self.video_streams) > 0

    @computed_field
    @property
    def has_audio(self) -> bool:
        """True if at least one audio stream is present."""
        return len(self.audio_streams) > 0

    @property
    def primary_video(self) -> Optional[VideoStreamInfo]:
        """Convenience accessor for the first video stream, or None."""
        return self.video_streams[0] if self.video_streams else None

    @property
    def primary_audio(self) -> Optional[AudioStreamInfo]:
        """Convenience accessor for the first audio stream, or None."""
        return self.audio_streams[0] if self.audio_streams else None

    @computed_field
    @property
    def is_portrait(self) -> bool:
        """True if the primary video stream is portrait orientation."""
        pv = self.primary_video
        return pv.is_portrait if pv else False

    @computed_field
    @property
    def is_landscape(self) -> bool:
        """True if the primary video stream is landscape orientation."""
        pv = self.primary_video
        return pv.is_landscape if pv else False


class ProxySettings(BaseModel):
    """Configuration parameters for generating lightweight proxy videos."""
    model_config = ConfigDict(frozen=True)

    target_short_edge: int = 540
    video_codec: str = "libx264"
    preset: str = "fast"
    crf: int = 26
    pixel_format: str = "yuv420p"
    audio_codec: str = "aac"
    audio_bitrate_kbps: int = 128
    audio_sample_rate_hz: int = 48000
    cpu_threads: int = 8
    overwrite: bool = False
    upscale: bool = False


class ProxyResult(BaseModel):
    """Result details returned after generating a proxy video."""
    model_config = ConfigDict(frozen=True)

    source_path: Path
    proxy_path: Path
    target_width: int
    target_height: int
    duration_seconds: float
    file_size_bytes: int
    reused_existing: bool = False
    command: List[str] = Field(default_factory=list)
    execution_time_seconds: float = 0.0
    has_audio: bool = True


class AudioExtractionResult(BaseModel):
    """Result details returned after extracting audio for transcription."""
    model_config = ConfigDict(frozen=True)

    source_path: Path
    output_path: Path
    sample_rate_hz: int = 16000
    channels: int = 1
    codec: str = "pcm_s16le"
    duration_seconds: float
    file_size_bytes: int
    reused_existing: bool = False
    command: List[str] = Field(default_factory=list)
    execution_time_seconds: float = 0.0


class WordInfo(BaseModel):
    """Word-level timing and confidence model for kinetic typography."""
    model_config = ConfigDict(frozen=True)

    word: str
    start: float
    end: float
    probability: Optional[float] = None


class SegmentInfo(BaseModel):
    """Transcription segment containing text, timing bounds, and word-level cues."""
    model_config = ConfigDict(frozen=True)

    id: int
    seek: Optional[int] = None
    start: float
    end: float
    text: str
    words: List[WordInfo] = Field(default_factory=list)
    avg_logprob: Optional[float] = None
    no_speech_prob: Optional[float] = None
    compression_ratio: Optional[float] = None


class TranscriptionSettings(BaseModel):
    """Configuration parameters for Faster-Whisper speech-to-text inference."""
    model_config = ConfigDict(frozen=True)

    model_size: str = "base"
    device: str = "cpu"
    compute_type: str = "int8"
    cpu_threads: int = 8
    language: Optional[str] = None
    word_timestamps: bool = True
    vad_filter: bool = True
    beam_size: int = 5
    temperature: float = 0.0
    keep_extracted_audio: bool = False


class TranscriptionResult(BaseModel):
    """Comprehensive validated transcription deliverable ready for edit-plan synthesis."""
    model_config = ConfigDict(frozen=True)

    source_path: Path
    audio_path: Optional[Path] = None
    language: str
    language_probability: Optional[float] = None
    duration_seconds: float
    duration_after_vad_seconds: Optional[float] = None
    text: str
    segments: List[SegmentInfo] = Field(default_factory=list)
    word_count: int
    model_size: str = "base"
    device: str = "cpu"
    compute_type: str = "int8"
    execution_time_seconds: float = 0.0
    model_init_time_seconds: float = 0.0
