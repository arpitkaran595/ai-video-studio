"""
core.timeline.converters — Adapters Connecting Analysis Outputs to Timeline Manifests

Provides clean, deterministic adapters to transform media analysis deliverables
(Faster-Whisper transcription results, PySceneDetect cut lists, FFprobe metadata)
into canonical timeline models without inventing missing timing data or mutating sources.
"""

import math
from pathlib import Path
from typing import List, Optional, Union

from core.analyzer.models import MediaMetadata, TranscriptionResult
from core.timeline.models import (
    CandidateCutPoint,
    CaptionCue,
    CaptionStyle,
    MediaReference,
    WordCue,
)


def transcription_to_caption_cues(
    transcription: TranscriptionResult,
    timeline_offset: float = 0.0,
    default_style: Optional[CaptionStyle] = None,
) -> List[CaptionCue]:
    """
    Transform Faster-Whisper segments and word-level timings into timeline CaptionCues.

    Args:
        transcription: Validated TranscriptionResult from core.analyzer.transcriber.
        timeline_offset: Offset in seconds where this spoken dialogue begins on the timeline.
        default_style: Optional visual typography style configuration for the cues.

    Returns:
        List of validated CaptionCue instances mapped onto the timeline.
    """
    if not math.isfinite(timeline_offset) or math.isnan(timeline_offset) or timeline_offset < 0.0:
        raise ValueError(f"timeline_offset must be a finite non-negative number, got {timeline_offset}")

    if not transcription.segments:
        return []

    cues: List[CaptionCue] = []

    for seg in transcription.segments:
        # Validate segment timings
        if not math.isfinite(seg.start) or not math.isfinite(seg.end):
            continue

        cue_start = round(timeline_offset + seg.start, 3)
        cue_end = round(timeline_offset + seg.end, 3)

        # Enforce valid interval
        if cue_end <= cue_start:
            # Provide minimal delta if end equals start
            cue_end = round(cue_start + 0.05, 3)

        words_list: List[WordCue] = []
        if seg.words:
            for w in seg.words:
                if not math.isfinite(w.start) or not math.isfinite(w.end):
                    continue

                w_start = round(timeline_offset + w.start, 3)
                w_end = round(timeline_offset + w.end, 3)
                if w_end < w_start:
                    w_end = w_start

                words_list.append(
                    WordCue(
                        word=w.word,
                        start=w_start,
                        end=w_end,
                        probability=w.probability,
                    )
                )

        clean_text = seg.text.strip()
        if not clean_text:
            continue

        cues.append(
            CaptionCue(
                id=f"cue_{seg.id}",
                timeline_start=cue_start,
                timeline_end=cue_end,
                text=clean_text,
                words=words_list,
                style=default_style,
            )
        )

    return cues


def scene_cuts_to_candidate_points(
    cut_timestamps: List[float],
    source_name: str = "scene_detection",
    confidence_scores: Optional[List[float]] = None,
) -> List[CandidateCutPoint]:
    """
    Convert detected scene cut timestamps into candidate editorial cut suggestions.
    Candidate points indicate potential cut points for editorial logic; they are never
    treated as mandatory timeline splits.

    Args:
        cut_timestamps: List of timestamps in seconds.
        source_name: Name of the detection heuristic.
        confidence_scores: Optional list of confidence scores matching cut_timestamps.

    Returns:
        List of CandidateCutPoint models sorted chronologically.
    """
    candidates: List[CandidateCutPoint] = []

    for idx, ts in enumerate(cut_timestamps):
        if not math.isfinite(ts) or math.isnan(ts) or ts < 0.0:
            continue

        score = None
        if confidence_scores and idx < len(confidence_scores):
            raw_score = confidence_scores[idx]
            if math.isfinite(raw_score) and not math.isnan(raw_score):
                score = round(float(raw_score), 4)

        candidates.append(
            CandidateCutPoint(
                timestamp_seconds=round(float(ts), 4),
                source=source_name,
                score=score,
            )
        )

    return sorted(candidates, key=lambda c: c.timestamp_seconds)


def media_metadata_to_reference(
    media_id: str,
    metadata: MediaMetadata,
) -> MediaReference:
    """
    Convert a probed MediaMetadata model into a stable timeline MediaReference.

    Args:
        media_id: Unique identifier for this media within the EditPlan.
        metadata: Probed MediaMetadata from core.analyzer.probing.

    Returns:
        Validated MediaReference ready for inclusion in EditPlan.media_references.
    """
    pv = metadata.primary_video
    duration = metadata.duration_seconds or 0.0
    if duration <= 0.0:
        duration = 0.001  # Safe minimum positive duration

    return MediaReference(
        media_id=media_id,
        file_path=metadata.file_path,
        file_name=metadata.file_name,
        duration_seconds=round(duration, 4),
        file_size_bytes=metadata.file_size_bytes,
        has_video=metadata.has_video,
        has_audio=metadata.has_audio,
        width=pv.width if pv else None,
        height=pv.height if pv else None,
        fps=pv.fps if pv else None,
    )


def format_srt_timestamp(seconds: float) -> str:
    """Format seconds into standard SubRip timestamp format (HH:MM:SS,mmm)."""
    total_ms = max(0, int(round(seconds * 1000)))
    hours = total_ms // 3600000
    minutes = (total_ms % 3600000) // 60000
    secs = (total_ms % 60000) // 1000
    ms = total_ms % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def export_captions_to_srt(captions: List[CaptionCue], srt_path: Union[str, Path]) -> Path:
    """
    Export timeline CaptionCues to a standard SubRip (.srt) subtitle file.

    Args:
        captions: List of CaptionCue models.
        srt_path: Destination path for the .srt file.

    Returns:
        Path to the written .srt file.
    """
    path = Path(srt_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    sorted_cues = sorted(captions, key=lambda c: (c.timeline_start, c.id))
    blocks: List[str] = []

    for idx, cue in enumerate(sorted_cues, start=1):
        t_start = format_srt_timestamp(cue.timeline_start)
        t_end = format_srt_timestamp(cue.timeline_end)
        text = cue.text.strip()
        blocks.append(f"{idx}\n{t_start} --> {t_end}\n{text}\n")

    content = "\n".join(blocks)
    path.write_text(content, encoding="utf-8")
    return path


def format_ass_timestamp(seconds: float) -> str:
    """Format seconds into standard ASS timestamp format (H:MM:SS.cc)."""
    total_cs = max(0, int(round(seconds * 100)))
    hours = total_cs // 360000
    minutes = (total_cs % 360000) // 6000
    secs = (total_cs % 6000) // 100
    cs = total_cs % 100
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def export_captions_to_ass(
    captions: List[CaptionCue],
    ass_path: Union[str, Path],
    font_name: str = "Poppins-SemiBold",
    font_size: int = 62,
    play_res_x: int = 1080,
    play_res_y: int = 1920,
    margin_v: int = 360,
    primary_color_ass: str = "&H00FFFFFF",
    highlight_color_ass: str = "&H00E6FF",
    outline_color_ass: str = "&H00000000",
    outline_width: float = 4.5,
) -> Path:
    """
    Export timeline CaptionCues to an Advanced SubStation Alpha (.ass) subtitle file
    with custom typography, positioning, and highlight styling.
    """
    path = Path(ass_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_res_x}
PlayResY: {play_res_y}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{primary_color_ass},&H000000FF,{outline_color_ass},&H80000000,1,0,0,0,100,100,0,0,1,{outline_width},0,2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    dialogues: List[str] = []
    import re
    sorted_cues = sorted(captions, key=lambda c: (c.timeline_start, c.id))

    for cue in sorted_cues:
        t_start = format_ass_timestamp(cue.timeline_start)
        t_end = format_ass_timestamp(cue.timeline_end)
        text = cue.text.strip()

        if cue.highlight_word:
            hl = cue.highlight_word.strip()
            pattern = re.compile(rf"\b{re.escape(hl)}\b", re.IGNORECASE)
            if not pattern.search(text):
                pattern = re.compile(re.escape(hl), re.IGNORECASE)

            def _repl(m: re.Match) -> str:
                return f"{{\\c{highlight_color_ass}&}}{m.group(0)}{{\\c{primary_color_ass}&}}"

            text = pattern.sub(_repl, text, count=1)

        dialogues.append(f"Dialogue: 0,{t_start},{t_end},Default,,0,0,0,,{text}")

    full_ass = header + "\n".join(dialogues) + "\n"
    path.write_text(full_ass, encoding="utf-8")
    return path
