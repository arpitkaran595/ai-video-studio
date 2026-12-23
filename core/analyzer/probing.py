"""
core.analyzer.probing — FFprobe Media Metadata Extraction & Validation

Provides robust, safe, subprocess-based probing of multimedia assets using FFprobe.
Returns strongly typed Pydantic models with comprehensive error handling for missing streams,
corrupt containers, malformed rational rates, and timeout scenarios.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from core.analyzer.models import (
    AudioStreamInfo,
    MediaMetadata,
    VideoStreamInfo,
)


class MediaProbeError(Exception):
    """Base exception for all media probing errors."""
    pass


class MediaNotFoundError(FileNotFoundError, MediaProbeError):
    """Raised when the target media file does not exist on disk."""
    pass


class CorruptMediaError(MediaProbeError):
    """Raised when FFprobe cannot decode or parse the container or streams."""
    pass


class MediaProbeTimeoutError(MediaProbeError):
    """Raised when the FFprobe process exceeds the allocated timeout."""
    pass


def get_ffprobe_executable() -> str:
    """
    Locate the ffprobe executable on PATH or via known user-scope WinGet locations.
    Raises FileNotFoundError if ffprobe is unavailable.
    """
    found = shutil.which("ffprobe")
    if found:
        return found

    # Fallback to known WinGet installation directory on this host
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        winget_candidate = (
            Path(local_app_data)
            / "Microsoft"
            / "WinGet"
            / "Packages"
            / "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
            / "ffmpeg-9.0.2-full_build"
            / "bin"
            / "ffprobe.exe"
        )
        if winget_candidate.exists():
            return str(winget_candidate)

    raise FileNotFoundError(
        "ffprobe executable was not found on PATH or in known WinGet installation directories."
    )


def parse_rational_rate(rate_str: Optional[str]) -> Optional[float]:
    """
    Safely parse a rational frame rate string (e.g. '30/1', '24000/1001') into a float.
    Returns None if the value is invalid, zero-divided, empty, or '0/0'.
    """
    if not rate_str or not isinstance(rate_str, str):
        return None

    cleaned = rate_str.strip()
    if cleaned in ("", "0/0", "N/A", "0"):
        return None

    try:
        if "/" in cleaned:
            num_str, den_str = cleaned.split("/", 1)
            num = float(num_str)
            den = float(den_str)
            if den == 0.0 or num == 0.0:
                return None
            return num / den
        val = float(cleaned)
        return val if val > 0.0 else None
    except (ValueError, ZeroDivisionError):
        return None


def _parse_safe_int(val: Any) -> Optional[int]:
    """Safely convert a string/number to int, ignoring 'N/A' or invalid values."""
    if val is None or val == "N/A" or val == "":
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


def _parse_safe_float(val: Any) -> Optional[float]:
    """Safely convert a string/number to float, ignoring 'N/A' or invalid values."""
    if val is None or val == "N/A" or val == "":
        return None
    try:
        parsed = float(val)
        return parsed if parsed >= 0.0 else None
    except (ValueError, TypeError):
        return None


def probe_media(
    file_path: Union[str, Path],
    timeout_seconds: float = 30.0,
    ffprobe_bin: Optional[str] = None,
) -> MediaMetadata:
    """
    Probe a media file using FFprobe and return a validated MediaMetadata model.

    Args:
        file_path: Path to the media file to inspect.
        timeout_seconds: Maximum time in seconds to wait for FFprobe.
        ffprobe_bin: Optional explicit path to the ffprobe executable.

    Returns:
        MediaMetadata containing validated container, video, and audio stream data.

    Raises:
        MediaNotFoundError: If file_path does not exist or is not a regular file.
        MediaProbeTimeoutError: If FFprobe execution exceeds timeout_seconds.
        CorruptMediaError: If FFprobe encounters an unreadable file or invalid container.
        MediaProbeError: For any other unexpected probing failures.
    """
    target = Path(file_path).resolve()
    if not target.exists() or not target.is_file():
        raise MediaNotFoundError(f"Media file not found or is not a regular file: {target}")

    bin_path = ffprobe_bin or get_ffprobe_executable()

    cmd = [
        bin_path,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(target),
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise MediaProbeTimeoutError(
            f"FFprobe timed out after {timeout_seconds} seconds while probing '{target}'"
        ) from exc
    except Exception as exc:
        raise MediaProbeError(f"Failed to execute FFprobe subprocess on '{target}': {exc}") from exc

    if result.returncode != 0:
        err_msg = result.stderr.strip() or f"FFprobe exited with code {result.returncode}"
        raise CorruptMediaError(f"FFprobe failed to process '{target}': {err_msg}")

    try:
        raw_json = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CorruptMediaError(f"Failed to parse FFprobe JSON output for '{target}': {exc}") from exc

    if not isinstance(raw_json, dict) or "format" not in raw_json:
        raise CorruptMediaError(f"FFprobe returned invalid metadata dictionary for '{target}'.")

    format_data: Dict[str, Any] = raw_json.get("format", {})
    streams_data: List[Dict[str, Any]] = raw_json.get("streams", [])

    # Extract format-level attributes
    container_format = format_data.get("format_name", "unknown")
    container_long_name = format_data.get("format_long_name")
    duration = _parse_safe_float(format_data.get("duration"))
    overall_bit_rate = _parse_safe_int(format_data.get("bit_rate"))

    # File size fallback if FFprobe reports None
    file_size = _parse_safe_int(format_data.get("size"))
    if file_size is None or file_size <= 0:
        file_size = target.stat().st_size

    video_streams: List[VideoStreamInfo] = []
    audio_streams: List[AudioStreamInfo] = []

    for stream in streams_data:
        codec_type = stream.get("codec_type")

        if codec_type == "video":
            # Determine best frame rate
            avg_rate = parse_rational_rate(stream.get("avg_frame_rate"))
            r_rate = parse_rational_rate(stream.get("r_frame_rate"))
            fps = avg_rate or r_rate or 0.0

            rational_str = stream.get("avg_frame_rate") or stream.get("r_frame_rate")

            video_streams.append(
                VideoStreamInfo(
                    index=int(stream.get("index", len(video_streams))),
                    codec_name=str(stream.get("codec_name", "unknown")),
                    codec_long_name=stream.get("codec_long_name"),
                    profile=stream.get("profile"),
                    width=int(stream.get("width", 0)),
                    height=int(stream.get("height", 0)),
                    aspect_ratio=stream.get("display_aspect_ratio"),
                    sample_aspect_ratio=stream.get("sample_aspect_ratio"),
                    pixel_format=stream.get("pix_fmt"),
                    fps=fps,
                    frame_rate_rational=rational_str,
                    duration_seconds=_parse_safe_float(stream.get("duration")),
                    frame_count=_parse_safe_int(stream.get("nb_frames")),
                    bit_rate=_parse_safe_int(stream.get("bit_rate")),
                )
            )

        elif codec_type == "audio":
            sample_rate = _parse_safe_int(stream.get("sample_rate")) or 0
            channels = _parse_safe_int(stream.get("channels")) or 1

            audio_streams.append(
                AudioStreamInfo(
                    index=int(stream.get("index", len(audio_streams))),
                    codec_name=str(stream.get("codec_name", "unknown")),
                    codec_long_name=stream.get("codec_long_name"),
                    profile=stream.get("profile"),
                    sample_rate=sample_rate,
                    channels=channels,
                    channel_layout=stream.get("channel_layout"),
                    duration_seconds=_parse_safe_float(stream.get("duration")),
                    bit_rate=_parse_safe_int(stream.get("bit_rate")),
                )
            )

    # Fallback duration from primary stream if format duration is absent
    if duration is None:
        if video_streams and video_streams[0].duration_seconds is not None:
            duration = video_streams[0].duration_seconds
        elif audio_streams and audio_streams[0].duration_seconds is not None:
            duration = audio_streams[0].duration_seconds

    return MediaMetadata(
        file_path=target,
        file_name=target.name,
        file_size_bytes=file_size,
        container_format=container_format,
        container_long_name=container_long_name,
        duration_seconds=duration,
        overall_bit_rate=overall_bit_rate,
        video_streams=video_streams,
        audio_streams=audio_streams,
    )
