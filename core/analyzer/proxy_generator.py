"""
core.analyzer.proxy_generator — FFmpeg-Based Lightweight Video Proxy Generation

Generates low-resolution H.264 proxy videos (540p / 720p) for high-performance scrubbing,
preview rendering, and computer vision analysis. Guarantees source immutability,
even macroblock dimensions, and deterministic CPU encoding without GPU VRAM impact.
"""

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple, Union

from core.analyzer.models import MediaMetadata, ProxyResult, ProxySettings
from core.analyzer.probing import (
    MediaNotFoundError,
    get_ffprobe_executable,
    probe_media,
)


class ProxyGenerationError(Exception):
    """Raised when proxy video generation fails."""
    pass


def get_ffmpeg_executable() -> str:
    """
    Locate the ffmpeg executable on PATH or via known user-scope WinGet locations.
    Raises FileNotFoundError if ffmpeg is unavailable.
    """
    found = shutil.which("ffmpeg")
    if found:
        return found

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
            / "ffmpeg.exe"
        )
        if winget_candidate.exists():
            return str(winget_candidate)

    raise FileNotFoundError(
        "ffmpeg executable was not found on PATH or in known WinGet installation directories."
    )


def _make_even(dim: int) -> int:
    """Ensure dimension is an even integer as required by H.264 / yuv420p encoders."""
    return dim if dim % 2 == 0 else dim + 1


def calculate_proxy_dimensions(
    src_width: int,
    src_height: int,
    target_short_edge: int = 540,
    upscale: bool = False,
) -> Tuple[int, int]:
    """
    Calculate proportional proxy dimensions preserving aspect ratio with even dimensions.

    Args:
        src_width: Source video width in pixels.
        src_height: Source video height in pixels.
        target_short_edge: Desired resolution of the shorter edge (e.g. 540 for 540p, 720 for 720p).
        upscale: If False, never increase dimensions if source is smaller than target_short_edge.

    Returns:
        Tuple of (target_width, target_height) both guaranteed to be even integers.
    """
    if src_width <= 0 or src_height <= 0:
        raise ValueError(f"Invalid source dimensions: {src_width}x{src_height}")

    is_portrait = src_height > src_width

    if is_portrait:
        # Shorter edge is width
        short_dim = src_width
        if not upscale and short_dim <= target_short_edge:
            target_w = short_dim
            target_h = src_height
        else:
            target_w = target_short_edge
            target_h = int(round((src_height / src_width) * target_w))
    else:
        # Shorter edge is height (landscape or square)
        short_dim = src_height
        if not upscale and short_dim <= target_short_edge:
            target_w = src_width
            target_h = short_dim
        else:
            target_h = target_short_edge
            target_w = int(round((src_width / src_height) * target_h))

    return _make_even(target_w), _make_even(target_h)


def generate_proxy(
    source_path: Union[str, Path],
    output_dir: Optional[Union[str, Path]] = None,
    output_path: Optional[Union[str, Path]] = None,
    settings: Optional[ProxySettings] = None,
    timeout_seconds: float = 300.0,
    ffmpeg_bin: Optional[str] = None,
) -> ProxyResult:
    """
    Generate a lightweight H.264 proxy video from source media using CPU encoding.

    Args:
        source_path: Path to the source video file (treated as strictly read-only).
        output_dir: Directory where proxy will be written (defaults to media/proxies).
        output_path: Optional explicit output file path. Overrides output_dir if provided.
        settings: Optional ProxySettings; defaults to 540p fast preset.
        timeout_seconds: Maximum time allowed for FFmpeg encoding.
        ffmpeg_bin: Optional explicit path to ffmpeg executable.

    Returns:
        ProxyResult with full execution details and file metadata.

    Raises:
        MediaNotFoundError: If source_path does not exist.
        ProxyGenerationError: If encoding fails or source has no video streams.
    """
    source = Path(source_path).resolve()
    if not source.exists() or not source.is_file():
        raise MediaNotFoundError(f"Source video not found: {source}")

    cfg = settings or ProxySettings()
    bin_path = ffmpeg_bin or get_ffmpeg_executable()

    # Probe source media to inspect video and audio streams
    meta: MediaMetadata = probe_media(source)
    if not meta.has_video or meta.primary_video is None:
        raise ProxyGenerationError(
            f"Cannot generate video proxy: source file '{source.name}' has no video streams."
        )

    pv = meta.primary_video
    target_w, target_h = calculate_proxy_dimensions(
        src_width=pv.width,
        src_height=pv.height,
        target_short_edge=cfg.target_short_edge,
        upscale=cfg.upscale,
    )

    # Determine destination path
    if output_path is not None:
        destination = Path(output_path).resolve()
    else:
        out_directory = Path(output_dir or "media/proxies").resolve()
        out_directory.mkdir(parents=True, exist_ok=True)
        destination = out_directory / f"{source.stem}_proxy_{cfg.target_short_edge}p.mp4"

    # Handle overwrite policy: reuse existing proxy if valid and overwrite is False
    if destination.exists() and not cfg.overwrite:
        try:
            dest_meta = probe_media(destination)
            if dest_meta.has_video and dest_meta.primary_video:
                return ProxyResult(
                    source_path=source,
                    proxy_path=destination,
                    target_width=dest_meta.primary_video.width,
                    target_height=dest_meta.primary_video.height,
                    duration_seconds=dest_meta.duration_seconds or 0.0,
                    file_size_bytes=destination.stat().st_size,
                    reused_existing=True,
                    command=[],
                    execution_time_seconds=0.0,
                    has_audio=dest_meta.has_audio,
                )
        except Exception:
            # If existing file is invalid or corrupt, proceed with regeneration
            pass

    destination.parent.mkdir(parents=True, exist_ok=True)

    # Construct safe argument list for CPU encoding
    cmd = [
        bin_path,
        "-y",  # Overwrite at ffmpeg level if we reached here
        "-i",
        str(source),
        "-vf",
        f"scale={target_w}:{target_h}",
        "-c:v",
        cfg.video_codec,
        "-preset",
        cfg.preset,
        "-crf",
        str(cfg.crf),
        "-pix_fmt",
        cfg.pixel_format,
        "-threads",
        str(cfg.cpu_threads),
    ]

    if meta.has_audio:
        cmd.extend([
            "-c:a",
            cfg.audio_codec,
            "-b:a",
            f"{cfg.audio_bitrate_kbps}k",
            "-ar",
            str(cfg.audio_sample_rate_hz),
        ])
    else:
        cmd.append("-an")

    cmd.extend([
        "-avoid_negative_ts",
        "make_zero",
        "-fflags",
        "+genpts",
        str(destination),
    ])

    start_time = time.perf_counter()

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ProxyGenerationError(
            f"FFmpeg proxy encoding timed out after {timeout_seconds} seconds for '{source.name}'"
        ) from exc
    except Exception as exc:
        raise ProxyGenerationError(
            f"Failed to execute FFmpeg proxy subprocess for '{source.name}': {exc}"
        ) from exc

    elapsed = time.perf_counter() - start_time

    if proc.returncode != 0:
        err = proc.stderr.strip() or f"FFmpeg exited with code {proc.returncode}"
        raise ProxyGenerationError(f"FFmpeg proxy generation failed for '{source.name}': {err}")

    if not destination.exists() or destination.stat().st_size == 0:
        raise ProxyGenerationError(
            f"FFmpeg reported success but proxy file was not created or is empty: '{destination}'"
        )

    # Probe generated proxy to verify streams and timing
    proxy_meta = probe_media(destination)
    if not proxy_meta.has_video or proxy_meta.primary_video is None:
        raise ProxyGenerationError(
            f"Generated proxy at '{destination}' has no readable video stream."
        )

    return ProxyResult(
        source_path=source,
        proxy_path=destination,
        target_width=proxy_meta.primary_video.width,
        target_height=proxy_meta.primary_video.height,
        duration_seconds=proxy_meta.duration_seconds or 0.0,
        file_size_bytes=destination.stat().st_size,
        reused_existing=False,
        command=cmd,
        execution_time_seconds=round(elapsed, 4),
        has_audio=proxy_meta.has_audio,
    )
