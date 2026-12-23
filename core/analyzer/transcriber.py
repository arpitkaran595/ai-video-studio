"""
core.analyzer.transcriber — Local Speech Transcription via Faster-Whisper

Provides a robust, CPU-quantized (INT8) wrapper around Faster-Whisper with word-level
timestamp extraction, VAD filtering, automatic language detection, timestamp validation,
and persistent model caching. Guarantees source media immutability and safe temporary
audio cleanup.
"""

import math
import os
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

from core.analyzer.audio_extractor import (
    AudioExtractionError,
    NoAudioStreamError,
    extract_audio_for_transcription,
)
from core.analyzer.models import (
    MediaMetadata,
    SegmentInfo,
    TranscriptionResult,
    TranscriptionSettings,
    WordInfo,
)
from core.analyzer.probing import (
    CorruptMediaError,
    MediaNotFoundError,
    probe_media,
)


class TranscriptionError(Exception):
    """Base exception for speech transcription errors."""
    pass


class EmptyAudioError(TranscriptionError):
    """Raised when target audio is empty or has non-positive duration."""
    pass


class TranscriberModelError(TranscriptionError):
    """Raised when Faster-Whisper model loading or inference fails."""
    pass


class Transcriber:
    """
    Stateful transcription engine managing WhisperModel lifecycle and memory.
    Caches model instances across invocations to avoid expensive reload penalties.
    """

    def __init__(self, default_settings: Optional[TranscriptionSettings] = None):
        self._default_settings = default_settings or TranscriptionSettings()
        self._model = None
        self._cached_key: Optional[Tuple[str, str, str, int]] = None
        self._model_init_time: float = 0.0

    def get_model(self, settings: Optional[TranscriptionSettings] = None):
        """
        Retrieve or initialize the cached WhisperModel for the requested configuration.
        """
        cfg = settings or self._default_settings
        key = (cfg.model_size, cfg.device, cfg.compute_type, cfg.cpu_threads)

        if self._model is not None and self._cached_key == key:
            return self._model, 0.0

        try:
            import faster_whisper
        except ImportError as exc:
            raise TranscriberModelError(
                "faster-whisper is not installed in the active Python environment."
            ) from exc

        t0 = time.perf_counter()
        try:
            model = faster_whisper.WhisperModel(
                model_size_or_path=cfg.model_size,
                device=cfg.device,
                compute_type=cfg.compute_type,
                cpu_threads=cfg.cpu_threads,
            )
        except Exception as exc:
            raise TranscriberModelError(
                f"Failed to load Faster-Whisper model '{cfg.model_size}' "
                f"({cfg.device}/{cfg.compute_type}): {exc}"
            ) from exc

        self._model_init_time = time.perf_counter() - t0
        self._model = model
        self._cached_key = key

        return self._model, self._model_init_time

    def transcribe(
        self,
        source_path: Union[str, Path],
        settings: Optional[TranscriptionSettings] = None,
        job_dir: Optional[Union[str, Path]] = None,
    ) -> TranscriptionResult:
        """
        Transcribe audio or video into validated segment and word-level timestamps.

        Args:
            source_path: Path to the media file (WAV audio or video file).
            settings: Optional TranscriptionSettings configuration.
            job_dir: Optional directory for staging temporary extracted audio.

        Returns:
            TranscriptionResult with validated transcript, segments, and word cues.

        Raises:
            MediaNotFoundError: If source_path does not exist.
            NoAudioStreamError: If the media file has no audio stream.
            EmptyAudioError: If the audio duration is non-positive or empty.
            TranscriberModelError: If model loading or inference fails.
        """
        source = Path(source_path).resolve()
        if not source.exists() or not source.is_file():
            raise MediaNotFoundError(f"Media file not found: {source}")

        if source.stat().st_size == 0:
            raise EmptyAudioError(f"Cannot transcribe '{source.name}': file is empty (0 bytes).")

        cfg = settings or self._default_settings

        # Probe input media to verify audio stream and determine if extraction is required
        meta: MediaMetadata = probe_media(source)
        if not meta.has_audio or not meta.audio_streams:
            raise NoAudioStreamError(
                f"Cannot transcribe '{source.name}': file contains no audio streams."
            )

        duration = meta.duration_seconds or 0.0
        if duration <= 0.0:
            raise EmptyAudioError(
                f"Cannot transcribe '{source.name}': reported duration is {duration}s."
            )

        # Check if source is already an extracted 16kHz mono PCM WAV
        is_prepared_wav = (
            meta.container_format == "wav"
            and meta.audio_streams[0].sample_rate == 16000
            and meta.audio_streams[0].channels == 1
            and meta.audio_streams[0].codec_name == "pcm_s16le"
        )

        audio_to_transcribe: Path = source
        temp_extracted_path: Optional[Path] = None

        if not is_prepared_wav:
            # Extract temporary 16kHz mono WAV using audio_extractor
            out_directory = Path(job_dir or "media/proxies").resolve()
            out_directory.mkdir(parents=True, exist_ok=True)
            temp_name = f"{source.stem}_transcription_{int(time.time() * 1000)}.wav"
            target_wav = out_directory / temp_name

            extraction_res = extract_audio_for_transcription(
                source_path=source,
                output_path=target_wav,
                overwrite=True,
            )
            audio_to_transcribe = extraction_res.output_path
            temp_extracted_path = audio_to_transcribe

        try:
            model, init_time = self.get_model(cfg)

            start_infer = time.perf_counter()

            try:
                segments_gen, info = model.transcribe(
                    str(audio_to_transcribe),
                    language=cfg.language,
                    word_timestamps=cfg.word_timestamps,
                    vad_filter=cfg.vad_filter,
                    beam_size=cfg.beam_size,
                    temperature=cfg.temperature,
                )
            except Exception as exc:
                raise TranscriberModelError(
                    f"Inference failed while transcribing '{source.name}': {exc}"
                ) from exc

            validated_segments: List[SegmentInfo] = []

            for raw_seg in segments_gen:
                seg_start = float(raw_seg.start)
                seg_end = float(raw_seg.end)

                # Validate timestamp sanity
                if not (math.isfinite(seg_start) and math.isfinite(seg_end)):
                    continue
                seg_start = max(0.0, seg_start)
                seg_end = max(seg_start, seg_end)

                words_list: List[WordInfo] = []
                if cfg.word_timestamps and getattr(raw_seg, "words", None):
                    for w in raw_seg.words:
                        w_start = float(w.start)
                        w_end = float(w.end)
                        if not (math.isfinite(w_start) and math.isfinite(w_end)):
                            continue
                        w_start = max(0.0, w_start)
                        w_end = max(w_start, w_end)
                        word_str = str(w.word).strip()
                        prob = float(w.probability) if getattr(w, "probability", None) is not None else None

                        words_list.append(
                            WordInfo(
                                word=word_str,
                                start=round(w_start, 3),
                                end=round(w_end, 3),
                                probability=round(prob, 4) if prob is not None else None,
                            )
                        )

                clean_text = str(raw_seg.text).strip()

                validated_segments.append(
                    SegmentInfo(
                        id=int(raw_seg.id),
                        seek=int(raw_seg.seek) if hasattr(raw_seg, "seek") else None,
                        start=round(seg_start, 3),
                        end=round(seg_end, 3),
                        text=clean_text,
                        words=words_list,
                        avg_logprob=round(float(raw_seg.avg_logprob), 4)
                        if hasattr(raw_seg, "avg_logprob") and raw_seg.avg_logprob is not None
                        else None,
                        no_speech_prob=round(float(raw_seg.no_speech_prob), 4)
                        if hasattr(raw_seg, "no_speech_prob") and raw_seg.no_speech_prob is not None
                        else None,
                        compression_ratio=round(float(raw_seg.compression_ratio), 4)
                        if hasattr(raw_seg, "compression_ratio") and raw_seg.compression_ratio is not None
                        else None,
                    )
                )

            infer_elapsed = time.perf_counter() - start_infer

            # Construct aggregated transcript text
            full_text = " ".join(s.text for s in validated_segments if s.text).strip()

            # Calculate total word count
            if cfg.word_timestamps:
                total_words = sum(len(s.words) for s in validated_segments)
            else:
                total_words = len(full_text.split()) if full_text else 0

            detected_lang = str(info.language) if info and info.language else (cfg.language or "unknown")
            lang_prob = (
                round(float(info.language_probability), 4)
                if info and hasattr(info, "language_probability") and info.language_probability is not None
                else None
            )
            aud_duration = float(info.duration) if info and hasattr(info, "duration") else duration
            vad_duration = (
                float(info.duration_after_vad)
                if info and hasattr(info, "duration_after_vad") and info.duration_after_vad is not None
                else None
            )

            return TranscriptionResult(
                source_path=source,
                audio_path=audio_to_transcribe if cfg.keep_extracted_audio or is_prepared_wav else None,
                language=detected_lang,
                language_probability=lang_prob,
                duration_seconds=round(aud_duration, 3),
                duration_after_vad_seconds=round(vad_duration, 3) if vad_duration is not None else None,
                text=full_text,
                segments=validated_segments,
                word_count=total_words,
                model_size=cfg.model_size,
                device=cfg.device,
                compute_type=cfg.compute_type,
                execution_time_seconds=round(infer_elapsed, 4),
                model_init_time_seconds=round(init_time, 4),
            )

        finally:
            # Clean up temporary audio file if extracted and not explicitly retained
            if temp_extracted_path is not None and not cfg.keep_extracted_audio:
                try:
                    if temp_extracted_path.exists():
                        temp_extracted_path.unlink()
                except OSError:
                    pass


# Shared module-level transcriber instance
_SHARED_TRANSCRIBER = Transcriber()


def transcribe(
    source_path: Union[str, Path],
    settings: Optional[TranscriptionSettings] = None,
    job_dir: Optional[Union[str, Path]] = None,
) -> TranscriptionResult:
    """
    Convenience function to transcribe media using the shared cached Transcriber instance.
    """
    return _SHARED_TRANSCRIBER.transcribe(source_path=source_path, settings=settings, job_dir=job_dir)
