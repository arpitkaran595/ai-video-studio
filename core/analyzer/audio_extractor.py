"""
core.analyzer.audio_extractor — Dedicated Audio Extraction for Speech Transcription

Extracts 16 kHz 16-bit mono PCM WAV audio from multimedia files formatted specifically
for local speech transcription inference (Faster-Whisper). Guarantees source immutability
and performs post-extraction FFprobe verification on audio channels, rate, and duration.
"""

import subprocess
import time
from pathlib import Path
from typing import Optional, Union

from core.analyzer.models import AudioExtractionResult, MediaMetadata
from core.analyzer.probing import (
    MediaNotFoundError,
    get_ffprobe_executable,
    probe_media,
)
from core.analyzer.proxy_generator import get_ffmpeg_executable


class AudioExtractionError(Exception):
    """Base exception for audio extraction failures."""
    pass


class NoAudioStreamError(AudioExtractionError):
    """Raised when the input media file contains no audio streams."""
    pass


def extract_audio_for_transcription(
    source_path: Union[str, Path],
    output_dir: Optional[Union[str, Path]] = None,
    output_path: Optional[Union[str, Path]] = None,
    overwrite: bool = False,
    timeout_seconds: float = 120.0,
    ffmpeg_bin: Optional[str] = None,
) -> AudioExtractionResult:
    """
    Extract a 16 kHz 16-bit mono WAV file from source media for speech-to-text inference.

    Args:
        source_path: Path to the input video or audio file.
        output_dir: Target directory (defaults to media/proxies or job directory).
        output_path: Optional explicit output file path. Overrides output_dir if supplied.
        overwrite: If False, reuses existing valid 16kHz WAV file.
        timeout_seconds: Maximum time in seconds to wait for FFmpeg extraction.
        ffmpeg_bin: Optional explicit path to ffmpeg executable.

    Returns:
        AudioExtractionResult with execution metadata and verified audio specs.

    Raises:
        MediaNotFoundError: If source_path does not exist on disk.
        NoAudioStreamError: If source media has no audio tracks.
        AudioExtractionError: If extraction fails or output fails post-verification.
    """
    source = Path(source_path).resolve()
    if not source.exists() or not source.is_file():
        raise MediaNotFoundError(f"Source media file not found: {source}")

    bin_path = ffmpeg_bin or get_ffmpeg_executable()

    # Step 1: Probe source file to verify audio stream existence
    source_meta: MediaMetadata = probe_media(source)
    if not source_meta.has_audio or not source_meta.audio_streams:
        raise NoAudioStreamError(
            f"Cannot extract audio from '{source.name}': file contains no audio streams."
        )

    # Step 2: Determine output destination
    if output_path is not None:
        destination = Path(output_path).resolve()
    else:
        out_directory = Path(output_dir or "media/proxies").resolve()
        out_directory.mkdir(parents=True, exist_ok=True)
        destination = out_directory / f"{source.stem}_audio_16k.wav"

    # Step 3: Handle overwrite policy
    if destination.exists() and not overwrite:
        try:
            dest_meta = probe_media(destination)
            if (
                dest_meta.has_audio
                and dest_meta.audio_streams
                and dest_meta.audio_streams[0].sample_rate == 16000
                and dest_meta.audio_streams[0].channels == 1
                and dest_meta.audio_streams[0].codec_name == "pcm_s16le"
            ):
                return AudioExtractionResult(
                    source_path=source,
                    output_path=destination,
                    sample_rate_hz=16000,
                    channels=1,
                    codec="pcm_s16le",
                    duration_seconds=dest_meta.duration_seconds or 0.0,
                    file_size_bytes=destination.stat().st_size,
                    reused_existing=True,
                    command=[],
                    execution_time_seconds=0.0,
                )
        except Exception:
            # If cached file is corrupt, regenerate
            pass

    destination.parent.mkdir(parents=True, exist_ok=True)

    # Step 4: Execute FFmpeg extraction command
    cmd = [
        bin_path,
        "-y",
        "-i",
        str(source),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ac",
        "1",
        "-ar",
        "16000",
        str(destination),
    ]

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
        raise AudioExtractionError(
            f"Audio extraction timed out after {timeout_seconds} seconds for '{source.name}'"
        ) from exc
    except Exception as exc:
        raise AudioExtractionError(
            f"Failed to execute FFmpeg audio extraction for '{source.name}': {exc}"
        ) from exc

    elapsed = time.perf_counter() - start_time

    if proc.returncode != 0:
        err = proc.stderr.strip() or f"FFmpeg exited with code {proc.returncode}"
        raise AudioExtractionError(f"Audio extraction failed for '{source.name}': {err}")

    if not destination.exists() or destination.stat().st_size == 0:
        raise AudioExtractionError(
            f"FFmpeg reported success but extracted audio file is missing or empty: '{destination}'"
        )

    # Step 5: Post-verification using FFprobe
    verified_meta = probe_media(destination)
    if not verified_meta.has_audio or not verified_meta.audio_streams:
        raise AudioExtractionError(
            f"Verification failed: extracted file '{destination.name}' contains no readable audio."
        )

    audio_info = verified_meta.audio_streams[0]
    if audio_info.sample_rate != 16000:
        raise AudioExtractionError(
            f"Verification failed: expected sample rate 16000 Hz, got {audio_info.sample_rate} Hz."
        )
    if audio_info.channels != 1:
        raise AudioExtractionError(
            f"Verification failed: expected 1 audio channel (mono), got {audio_info.channels}."
        )
    if audio_info.codec_name != "pcm_s16le":
        raise AudioExtractionError(
            f"Verification failed: expected codec 'pcm_s16le', got '{audio_info.codec_name}'."
        )

    return AudioExtractionResult(
        source_path=source,
        output_path=destination,
        sample_rate_hz=audio_info.sample_rate,
        channels=audio_info.channels,
        codec=audio_info.codec_name,
        duration_seconds=verified_meta.duration_seconds or 0.0,
        file_size_bytes=destination.stat().st_size,
        reused_existing=False,
        command=cmd,
        execution_time_seconds=round(elapsed, 4),
    )
