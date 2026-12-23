"""
core.timeline.refiner — Explicit EditPlan Proposal Refinement & Cut Splitting

Transforms candidate cut points or explicit user selections into actual clip boundaries
in a new canonical EditPlan. Enforces frame alignment, minimum clip duration, source bounds,
stable clip IDs, and preserves media references and subtitle timings deterministically.
Includes conservative dialogue-tightening mode for safe speech-pause dead-air trimming.
"""

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from pydantic import BaseModel, ConfigDict, Field

from core.timeline.models import (
    AudioTrackPlan,
    CaptionCue,
    ClipPlan,
    EditPlan,
    WordCue,
)


class RefinementResult(BaseModel):
    """Deliverable metadata detailing the outcome of applying cuts to an EditPlan."""
    model_config = ConfigDict(frozen=True)

    refined_plan: EditPlan
    applied_cuts: List[float] = Field(default_factory=list)
    skipped_cuts: List[Dict[str, Any]] = Field(default_factory=list)
    clip_count_before: int
    clip_count_after: int
    notes: List[str] = Field(default_factory=list)
    trimmed_intervals: List[Dict[str, Any]] = Field(default_factory=list)
    duration_saved_seconds: float = 0.0


def map_source_time_to_timeline(source_time: float, clips: List[ClipPlan]) -> float:
    """
    Map a source media timestamp to the assembled timeline using piecewise linear mapping.
    Within kept clips, computes exact timeline placement.
    Within trimmed gaps, clamps to the nearest adjacent clip boundary.
    """
    if not clips:
        return round(source_time, 4)

    for c in clips:
        if c.source_in <= source_time <= c.source_out:
            offset = (source_time - c.source_in) / c.speed
            return round(c.timeline_start + offset, 4)

    if source_time <= clips[0].source_in:
        return clips[0].timeline_start
    if source_time >= clips[-1].source_out:
        return clips[-1].timeline_end

    for i in range(len(clips) - 1):
        c1 = clips[i]
        c2 = clips[i + 1]
        if c1.source_out < source_time < c2.source_in:
            mid = (c1.source_out + c2.source_in) / 2.0
            return c1.timeline_end if source_time <= mid else c2.timeline_start

    return round(source_time, 4)


def resynchronize_captions(
    captions: List[CaptionCue],
    clips: List[ClipPlan],
) -> List[CaptionCue]:
    """
    Resynchronize caption cues and word timings onto the tightened timeline.
    Guarantees monotonic timings and valid intervals.
    """
    if not captions or not clips:
        return list(captions)

    synced_cues: List[CaptionCue] = []
    for cue in captions:
        new_words: List[WordCue] = []
        if cue.words:
            for w in cue.words:
                w_start = map_source_time_to_timeline(w.start, clips)
                w_end = map_source_time_to_timeline(w.end, clips)
                if w_end < w_start:
                    w_end = w_start
                new_words.append(
                    WordCue(
                        word=w.word,
                        start=w_start,
                        end=w_end,
                        probability=w.probability,
                    )
                )

        cue_start = map_source_time_to_timeline(cue.timeline_start, clips)
        cue_end = map_source_time_to_timeline(cue.timeline_end, clips)
        if cue_end <= cue_start:
            cue_end = round(cue_start + 0.1, 4)

        synced_cues.append(
            CaptionCue(
                id=cue.id,
                timeline_start=cue_start,
                timeline_end=cue_end,
                text=cue.text,
                words=new_words,
                highlight_word=cue.highlight_word,
                style=cue.style,
            )
        )

    return synced_cues


def tighten_dialogue_pauses(
    plan: EditPlan,
    breath_margin_seconds: float = 0.10,
    min_pause_to_trim_seconds: float = 0.30,
    min_trim_duration_seconds: float = 0.10,
    min_clip_duration_seconds: float = 0.50,
    zoom_compensation: bool = False,
) -> RefinementResult:
    """
    Conservative dialogue tightening mode that detects inter-phrase silences
    and trims excess dead air while preserving spoken words and natural breathing room.

    Guarantees:
    - Never cuts inside a word: respects word boundaries and adds breath margin.
    - Preserves minimum breath margin (default: 100ms per side).
    - Frame-snaps all trim and clip boundaries to timeline frame boundaries.
    - Synchronizes captions and word timings monotonically.
    - Preserves audio-video sync by slicing audio tracks to match video clips.
    - Integrates visual scene cuts when they meet minimum clip duration.
    - Completely deterministic and reversible.

    Args:
        plan: Input EditPlan.
        breath_margin_seconds: Safety buffer retained around speech (default: 0.10s / 100ms).
        min_pause_to_trim_seconds: Minimum silence duration to consider for trimming (default: 0.30s).
        min_trim_duration_seconds: Minimum trim segment to execute (default: 0.10s).
        min_clip_duration_seconds: Minimum duration for any assembled clip segment (default: 0.50s).
        zoom_compensation: Optional alternating punch-in zoom on dialogue cuts (default: False).

    Returns:
        RefinementResult containing refined EditPlan, trimmed intervals, and duration saved.
    """
    settings = plan.settings
    fps = settings.fps

    skipped_cuts: List[Dict[str, Any]] = []
    notes: List[str] = []
    trimmed_intervals: List[Dict[str, Any]] = []
    valid_trims: List[Tuple[float, float]] = []

    cues = plan.captions
    if not cues or not plan.clips:
        notes.append("No dialogue captions or clips found to tighten; returning plan unchanged.")
        return RefinementResult(
            refined_plan=plan,
            applied_cuts=[],
            skipped_cuts=[],
            clip_count_before=len(plan.clips),
            clip_count_after=len(plan.clips),
            notes=notes,
            trimmed_intervals=[],
            duration_saved_seconds=0.0,
        )

    media_id = plan.clips[0].media_id
    media_ref = plan.media_references.get(media_id)
    file_name = media_ref.file_name if media_ref else media_id

    # 1. Detect candidate pauses between caption cues
    for i in range(len(cues) - 1):
        c1 = cues[i]
        c2 = cues[i + 1]
        w_last = c1.words[-1] if c1.words else None
        w_first = c2.words[0] if c2.words else None

        t_end = w_last.end if w_last else c1.timeline_end
        t_start = w_first.start if w_first else c2.timeline_start
        raw_gap = round(t_start - t_end, 4)
        word_prev = w_last.word if w_last else ""
        word_next = w_first.word if w_first else ""

        if raw_gap < min_pause_to_trim_seconds:
            skipped_cuts.append({
                "timestamp": round((t_end + t_start) / 2.0, 3),
                "reason": f"Pause duration ({raw_gap:.3f}s) between '{word_prev}' and '{word_next}' is below min_pause threshold ({min_pause_to_trim_seconds:.3f}s)",
            })
            continue

        # Calculate trim bounds with breath margin
        t_trim_start = t_end + breath_margin_seconds
        t_trim_end = t_start - breath_margin_seconds

        f_start = settings.seconds_to_frames(t_trim_start)
        f_end = settings.seconds_to_frames(t_trim_end)
        snap_start = settings.frames_to_seconds(f_start)
        snap_end = settings.frames_to_seconds(f_end)

        # Enforce strict safety: never cut into words
        if snap_start < t_end:
            snap_start = settings.frames_to_seconds(settings.seconds_to_frames(t_end) + 1)
        if snap_end > t_start:
            snap_end = settings.frames_to_seconds(settings.seconds_to_frames(t_start) - 1)

        trim_dur = round(snap_end - snap_start, 4)
        if trim_dur < min_trim_duration_seconds:
            skipped_cuts.append({
                "timestamp": round(snap_start, 3),
                "reason": f"Trim duration ({trim_dur:.3f}s) between '{word_prev}' and '{word_next}' after retaining breath margin is below min_trim threshold ({min_trim_duration_seconds:.3f}s)",
            })
            continue

        valid_trims.append((snap_start, snap_end))
        trimmed_intervals.append({
            "source_in": round(snap_start, 4),
            "source_out": round(snap_end, 4),
            "duration_seconds": trim_dur,
            "duration_frames": settings.seconds_to_frames(trim_dur),
            "preceding_word": word_prev,
            "following_word": word_next,
            "raw_pause_seconds": round(raw_gap, 3),
            "breath_margin_retained_seconds": breath_margin_seconds,
        })

    if not valid_trims:
        notes.append(f"No speech pauses exceeded the min_pause threshold ({min_pause_to_trim_seconds:.2f}s); returning plan unchanged.")
        return RefinementResult(
            refined_plan=plan,
            applied_cuts=[],
            skipped_cuts=skipped_cuts,
            clip_count_before=len(plan.clips),
            clip_count_after=len(plan.clips),
            notes=notes,
            trimmed_intervals=[],
            duration_saved_seconds=0.0,
        )

    # 2. Compute kept intervals
    source_duration = max((c.source_out for c in plan.clips), default=plan.total_duration_seconds)
    kept_intervals: List[Tuple[float, float]] = []
    cur = 0.0
    for t_in, t_out in valid_trims:
        if t_in > cur:
            kept_intervals.append((cur, t_in))
        cur = t_out
    if cur < source_duration:
        kept_intervals.append((cur, source_duration))

    # 3. Integrate visual scene cuts that meet minimum clip duration
    scene_cuts = [
        cp.timestamp_seconds
        for cp in plan.candidate_cut_points
        if cp.source == "scenedetect"
    ]

    # Check for visual scene cuts swallowed by trimmed dead air
    for cut in scene_cuts:
        c_frame = settings.seconds_to_frames(cut)
        c_sec = settings.frames_to_seconds(c_frame)
        if any(t_in <= c_sec <= t_out for t_in, t_out in valid_trims):
            notes.append(
                f"Visual scene cut at {c_sec:.3f}s falls within trimmed speech pause; "
                f"dead air cleanly removed around transition."
            )

    split_segments: List[Tuple[float, float]] = []
    for k_in, k_out in kept_intervals:
        splits = [k_in]
        for cut in scene_cuts:
            c_frame = settings.seconds_to_frames(cut)
            c_sec = settings.frames_to_seconds(c_frame)

            # Skip cuts that fall inside any trimmed interval
            if any(t_in <= c_sec <= t_out for t_in, t_out in valid_trims):
                continue

            if k_in < c_sec < k_out:
                dur_before = round(c_sec - k_in, 4)
                dur_after = round(k_out - c_sec, 4)
                if dur_before >= min_clip_duration_seconds and dur_after >= min_clip_duration_seconds:
                    splits.append(c_sec)
                else:
                    skipped_cuts.append({
                        "timestamp": round(c_sec, 3),
                        "reason": f"Visual scene cut at {c_sec:.3f}s is too close (< {min_clip_duration_seconds:.3f}s) to adjacent trim boundary",
                    })

        splits.append(k_out)
        splits = sorted(list(set(splits)))
        for s_idx in range(len(splits) - 1):
            split_segments.append((splits[s_idx], splits[s_idx + 1]))

    # 4. Construct tightened clips
    new_clips: List[ClipPlan] = []
    new_audio_tracks: List[AudioTrackPlan] = []
    applied_cuts: List[float] = []
    current_timeline_sec = 0.0

    for idx, (seg_in, seg_out) in enumerate(split_segments):
        seg_dur = round(seg_out - seg_in, 4)
        seg_frames = settings.seconds_to_frames(seg_dur)

        tags = ["dialogue_tightened", "refined_cut", f"media:{media_id}"]
        if zoom_compensation:
            tags.append("punch_in:1.08" if idx % 2 == 1 else "zoom:1.0")

        rationale = (
            f"Dialogue-tightened clip {idx + 1} from '{file_name}' "
            f"[{seg_in:.3f}s -> {seg_out:.3f}s] ({seg_frames} frames @ {fps}fps)"
        )

        clip = ClipPlan(
            id=f"clip_{idx + 1}",
            media_id=media_id,
            source_in=round(seg_in, 4),
            source_out=round(seg_out, 4),
            timeline_start=round(current_timeline_sec, 4),
            duration=seg_dur,
            track="V1",
            speed=1.0,
            rationale=rationale,
            tags=tags,
        )
        new_clips.append(clip)

        if plan.audio_tracks or (media_ref and media_ref.has_audio):
            audio_clip = AudioTrackPlan(
                id=f"audio_{idx + 1}",
                media_id=media_id,
                source_in=round(seg_in, 4),
                source_out=round(seg_out, 4),
                timeline_start=round(current_timeline_sec, 4),
                duration=seg_dur,
                track="A1",
            )
            new_audio_tracks.append(audio_clip)

        if idx > 0:
            applied_cuts.append(round(current_timeline_sec, 4))

        current_timeline_sec = round(current_timeline_sec + seg_dur, 4)

    # 5. Resynchronize captions
    new_captions = resynchronize_captions(plan.captions, new_clips)

    # 6. Assemble refined canonical EditPlan
    duration_saved = round(source_duration - current_timeline_sec, 4)

    metadata = dict(plan.metadata)
    metadata["refined_from"] = plan.plan_id
    metadata["tightened_dialogue"] = True
    metadata["trimmed_intervals_count"] = len(trimmed_intervals)
    metadata["duration_saved_seconds"] = duration_saved
    metadata["breath_margin_seconds"] = breath_margin_seconds
    metadata["min_pause_to_trim_seconds"] = min_pause_to_trim_seconds
    metadata["zoom_compensation"] = zoom_compensation
    metadata["applied_cuts_count"] = len(applied_cuts)

    refined_plan = EditPlan(
        schema_version=plan.schema_version,
        plan_id=f"{plan.plan_id}_tightened",
        title=f"{plan.title} (Dialogue Tightened, {duration_saved:.2f}s trimmed)",
        created_at=plan.created_at,
        settings=plan.settings,
        media_references=dict(plan.media_references),
        clips=new_clips,
        audio_tracks=new_audio_tracks if new_audio_tracks else list(plan.audio_tracks),
        captions=new_captions,
        candidate_cut_points=list(plan.candidate_cut_points),
        metadata=metadata,
    ).with_deterministic_order()

    notes.append(
        f"Dialogue tightening applied: trimmed {len(trimmed_intervals)} speech pause(s) "
        f"saving {duration_saved:.3f}s of dead air ({settings.seconds_to_frames(duration_saved)} frames)."
    )
    notes.append(f"Timeline restructured into {len(new_clips)} clip(s) with synchronized dialogue captions.")

    return RefinementResult(
        refined_plan=refined_plan,
        applied_cuts=applied_cuts,
        skipped_cuts=skipped_cuts,
        clip_count_before=len(plan.clips),
        clip_count_after=len(new_clips),
        notes=notes,
        trimmed_intervals=trimmed_intervals,
        duration_saved_seconds=duration_saved,
    )


def refine_edit_plan_with_cuts(
    plan: EditPlan,
    selected_cut_seconds: Optional[List[float]] = None,
    source_filter: Optional[str] = None,
    min_clip_duration_seconds: float = 0.5,
    trim_speech_pauses: bool = False,
    breath_margin_seconds: float = 0.10,
    min_pause_to_trim_seconds: float = 0.30,
    zoom_compensation: bool = False,
) -> RefinementResult:
    """
    Split timeline clips at valid candidate cut points into an updated EditPlan.
    When trim_speech_pauses is True, activates conservative dialogue tightening mode.

    Guarantees:
    - Frame alignment: all cut timestamps snap to discrete timeline frame boundaries.
    - Minimum duration: segments shorter than min_clip_duration_seconds are not created.
    - Boundary protection: cuts cannot fall outside active clip source ranges.
    - Stable clip IDs: re-indexes clips deterministically (clip_1, clip_2, ...).
    - Preserves media references, audio tracks, and caption cues.
    - Explicit cut selection: only applies specified cuts or filtered candidate sources.
    - Reversible & deterministic: does not mutate the input EditPlan in-place.

    Default Behavior (when selected_cut_seconds and source_filter are None):
    - Selects candidate cuts from visual scene detection ('scenedetect').
    - If no visual cuts exist, applies no cuts and returns the plan unchanged with an explanatory note.

    Args:
        plan: Canonical source EditPlan.
        selected_cut_seconds: Optional explicit list of cut timestamps in seconds.
        source_filter: Optional candidate cut source name to filter by (e.g. 'scenedetect', 'speech_pause').
        min_clip_duration_seconds: Minimum length of a resulting clip segment in seconds (default: 0.5s).

    Returns:
        RefinementResult containing the refined EditPlan, applied cuts, and skipped cuts log.
    """
    if trim_speech_pauses:
        return tighten_dialogue_pauses(
            plan=plan,
            breath_margin_seconds=breath_margin_seconds,
            min_pause_to_trim_seconds=min_pause_to_trim_seconds,
            min_clip_duration_seconds=min_clip_duration_seconds,
            zoom_compensation=zoom_compensation,
        )

    settings = plan.settings
    fps = settings.fps
    min_frames = max(1, settings.seconds_to_frames(min_clip_duration_seconds))
    min_dur = settings.frames_to_seconds(min_frames)

    # 1. Determine candidate cut timestamps to evaluate
    notes: List[str] = []
    raw_cuts: List[float] = []

    if selected_cut_seconds is not None:
        raw_cuts = [float(c) for c in selected_cut_seconds]
        notes.append(f"Using {len(raw_cuts)} explicitly provided cut timestamp(s).")
    elif source_filter is not None:
        if source_filter.lower() == "all":
            raw_cuts = [cp.timestamp_seconds for cp in plan.candidate_cut_points]
            notes.append(f"Selected all {len(raw_cuts)} candidate cut(s).")
        else:
            raw_cuts = [
                cp.timestamp_seconds
                for cp in plan.candidate_cut_points
                if cp.source == source_filter
            ]
            notes.append(f"Selected {len(raw_cuts)} candidate cut(s) matching source filter '{source_filter}'.")
    else:
        # Default behavior: use visual scene cut candidates
        raw_cuts = [
            cp.timestamp_seconds
            for cp in plan.candidate_cut_points
            if cp.source == "scenedetect"
        ]
        if raw_cuts:
            notes.append(f"Default behavior: selected {len(raw_cuts)} visual scene candidate cut(s) ('scenedetect').")
        else:
            notes.append("Default behavior: no 'scenedetect' candidate cuts found in proposal; returning plan unchanged.")

    if not raw_cuts or not plan.clips:
        return RefinementResult(
            refined_plan=plan,
            applied_cuts=[],
            skipped_cuts=[],
            clip_count_before=len(plan.clips),
            clip_count_after=len(plan.clips),
            notes=notes,
        )

    # 2. Frame-snap, deduplicate, and sort candidate cuts
    skipped_cuts: List[Dict[str, Any]] = []
    seen_frames: Set[int] = set()
    snapped_cuts: List[float] = []

    for c in sorted(raw_cuts):
        if not math.isfinite(c) or math.isnan(c) or c <= 0.0:
            skipped_cuts.append({
                "timestamp": c,
                "reason": "Cut timestamp must be a finite, strictly positive number",
            })
            continue

        c_frame = settings.seconds_to_frames(c)
        c_sec = settings.frames_to_seconds(c_frame)

        if c_frame in seen_frames:
            skipped_cuts.append({
                "timestamp": c,
                "snapped_timestamp": c_sec,
                "reason": f"Duplicate cut timestamp (maps to same frame #{c_frame} as previous cut)",
            })
            continue

        seen_frames.add(c_frame)
        snapped_cuts.append(round(c_sec, 4))

    # Reject cuts that exceed the total timeline span
    timeline_end_max = max((c.timeline_end for c in plan.clips), default=0.0)
    in_range_cuts: List[float] = []
    for cut_t in snapped_cuts:
        if cut_t >= timeline_end_max:
            skipped_cuts.append({
                "timestamp": cut_t,
                "reason": f"Cut timestamp ({cut_t:.3f}s) is at or beyond total timeline duration ({timeline_end_max:.3f}s)",
            })
        else:
            in_range_cuts.append(cut_t)

    # 3. Apply cuts across clips sequentially
    new_clips: List[ClipPlan] = []
    applied_cuts: List[float] = []
    clip_counter = 1
    current_timeline_sec = 0.0

    for orig_clip in plan.clips:
        media_ref = plan.media_references.get(orig_clip.media_id)
        file_name = media_ref.file_name if media_ref else orig_clip.media_id

        # Find cuts that fall strictly within this clip's timeline range
        # Allow small tolerance for boundary checks
        clip_cuts: List[float] = []
        for cut_t in in_range_cuts:
            if cut_t <= orig_clip.timeline_start or cut_t >= orig_clip.timeline_end:
                continue

            # Verify minimum clip duration from start of clip
            dur_from_start = cut_t - orig_clip.timeline_start
            if dur_from_start < min_dur - 0.0001:
                skipped_cuts.append({
                    "timestamp": cut_t,
                    "reason": f"Violates minimum duration ({min_dur:.3f}s): only {dur_from_start:.3f}s from clip start",
                })
                continue

            # Verify minimum clip duration to end of clip
            dur_to_end = orig_clip.timeline_end - cut_t
            if dur_to_end < min_dur - 0.0001:
                skipped_cuts.append({
                    "timestamp": cut_t,
                    "reason": f"Violates minimum duration ({min_dur:.3f}s): only {dur_to_end:.3f}s before clip end",
                })
                continue

            # Verify distance from preceding cut in the same clip
            if clip_cuts:
                prev_cut = clip_cuts[-1]
                interval = cut_t - prev_cut
                if interval < min_dur - 0.0001:
                    skipped_cuts.append({
                        "timestamp": cut_t,
                        "reason": f"Violates minimum duration ({min_dur:.3f}s): only {interval:.3f}s after cut at {prev_cut:.3f}s",
                    })
                    continue

            clip_cuts.append(cut_t)

        if not clip_cuts:
            # Clip is not split; re-index with stable ID and accumulated timeline position
            dur = orig_clip.duration
            dur_frames = settings.seconds_to_frames(dur)
            new_clip = ClipPlan(
                id=f"clip_{clip_counter}",
                media_id=orig_clip.media_id,
                source_in=orig_clip.source_in,
                source_out=orig_clip.source_out,
                timeline_start=round(current_timeline_sec, 4),
                duration=dur,
                track=orig_clip.track,
                speed=orig_clip.speed,
                rationale=orig_clip.rationale or f"Clip {clip_counter} from '{file_name}'",
                tags=orig_clip.tags,
            )
            new_clips.append(new_clip)
            clip_counter += 1
            current_timeline_sec = round(current_timeline_sec + dur, 4)
            continue

        # Split clip into segments: [start -> cut_1], [cut_1 -> cut_2], ..., [cut_m -> end]
        segment_boundaries = [orig_clip.timeline_start] + clip_cuts + [orig_clip.timeline_end]

        for s_idx in range(len(segment_boundaries) - 1):
            seg_t_start = segment_boundaries[s_idx]
            seg_t_end = segment_boundaries[s_idx + 1]
            seg_dur = round(seg_t_end - seg_t_start, 4)
            seg_frames = settings.seconds_to_frames(seg_dur)

            # Map timeline offset back to source time based on speed
            src_offset_start = (seg_t_start - orig_clip.timeline_start) * orig_clip.speed
            src_offset_end = (seg_t_end - orig_clip.timeline_start) * orig_clip.speed

            seg_source_in = round(orig_clip.source_in + src_offset_start, 4)
            seg_source_out = round(orig_clip.source_in + src_offset_end, 4)

            rationale = (
                f"Refined cut segment {clip_counter} from '{file_name}' "
                f"[{seg_source_in:.3f}s -> {seg_source_out:.3f}s] "
                f"({seg_frames} frames @ {fps}fps, split at {seg_t_start:.3f}s)"
            )

            new_clip = ClipPlan(
                id=f"clip_{clip_counter}",
                media_id=orig_clip.media_id,
                source_in=seg_source_in,
                source_out=seg_source_out,
                timeline_start=round(current_timeline_sec, 4),
                duration=seg_dur,
                track=orig_clip.track,
                speed=orig_clip.speed,
                rationale=rationale,
                tags=["refined_cut", f"media:{orig_clip.media_id}"],
            )
            new_clips.append(new_clip)
            clip_counter += 1
            current_timeline_sec = round(current_timeline_sec + seg_dur, 4)

        applied_cuts.extend(clip_cuts)

    # 4. Construct updated canonical EditPlan
    metadata = dict(plan.metadata)
    metadata["refined_from"] = plan.plan_id
    metadata["applied_cuts_count"] = len(applied_cuts)
    metadata["applied_cuts"] = applied_cuts

    refined_plan = EditPlan(
        schema_version=plan.schema_version,
        plan_id=f"{plan.plan_id}_refined",
        title=f"{plan.title} (Refined with {len(applied_cuts)} cuts)",
        created_at=plan.created_at,
        settings=plan.settings,
        media_references=dict(plan.media_references),
        clips=new_clips,
        audio_tracks=list(plan.audio_tracks),
        captions=list(plan.captions),
        candidate_cut_points=list(plan.candidate_cut_points),
        metadata=metadata,
    ).with_deterministic_order()

    notes.append(
        f"Proposal refined: split {len(plan.clips)} clip(s) into {len(new_clips)} clip(s) "
        f"applying {len(applied_cuts)} cut boundary point(s)."
    )

    return RefinementResult(
        refined_plan=refined_plan,
        applied_cuts=applied_cuts,
        skipped_cuts=skipped_cuts,
        clip_count_before=len(plan.clips),
        clip_count_after=len(new_clips),
        notes=notes,
    )
