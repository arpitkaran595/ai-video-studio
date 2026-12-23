"""
core.exporters.remotion_manifest_builder — Canonical EditPlan to Remotion Manifest Adapter

Transforms an EditPlan (canonical timeline manifest) into a deterministic, validated
JSON manifest consumable by the Remotion motion graphics engine (web_studio/).

Key Features & Guarantees:
- Strict zero-destruction of source media.
- Seconds-to-frame discrete boundary conversion with documented rounding rules.
- 100% schema alignment with web_studio/src/types/manifest.ts (VerticalPromoProps and RemotionManifest).
- Preflight validation of referenced media files on disk (raises RemotionMediaNotFoundError).
- Structured warning reporting for unsupported Remotion composition features
  (video decoding in overlay-only templates, audio fades, speed changes, overlapping captions).
- Deterministic, byte-reproducible JSON output with stable sorting.
"""

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from pydantic import BaseModel, ConfigDict, Field

from core.timeline.models import (
    AudioTrackPlan,
    CaptionCue,
    ClipPlan,
    EditPlan,
    MediaReference,
    TimelineSettings,
    WordCue,
)


class RemotionExportError(Exception):
    """Base exception for Remotion manifest exporter failures."""
    pass


class RemotionMediaNotFoundError(RemotionExportError):
    """Raised when one or more media files referenced by the EditPlan do not exist on disk."""

    def __init__(self, media_id: str, file_path: Path, message: Optional[str] = None):
        self.media_id = media_id
        self.file_path = file_path
        msg = message or (
            f"Media file for asset '{media_id}' was not found on disk at: {file_path}. "
            "Please verify that the file exists and that the path in media_references is correct."
        )
        super().__init__(msg)


class RemotionValidationError(RemotionExportError):
    """Raised when an EditPlan fails validation criteria required for Remotion export."""
    pass


class RemotionExportWarning(BaseModel):
    """Structured notification for EditPlan features not faithfully representable in the Remotion template."""
    model_config = ConfigDict(frozen=True)

    code: str = Field(description="Unique machine-readable warning code (e.g. VIDEO_CLIPS_NOT_RENDERED)")
    message: str = Field(description="Human-readable warning explanation")
    details: Dict[str, Any] = Field(default_factory=dict, description="Contextual metadata for the warning")


class RemotionWordCue(BaseModel):
    """Per-word timing cue converted to discrete Remotion frames."""
    model_config = ConfigDict(frozen=True)

    word: str
    start_frame: int = Field(serialization_alias="startFrame", ge=0)
    end_frame: int = Field(serialization_alias="endFrame", ge=0)
    probability: Optional[float] = None


class RemotionCaptionStyle(BaseModel):
    """Stylistic metadata for on-screen typography."""
    model_config = ConfigDict(frozen=True)

    font_family: Optional[str] = Field(default=None, serialization_alias="fontFamily")
    font_size: Optional[int] = Field(default=None, serialization_alias="fontSize")
    primary_color: Optional[str] = Field(default=None, serialization_alias="primaryColor")
    highlight_color: Optional[str] = Field(default=None, serialization_alias="highlightColor")
    outline_color: Optional[str] = Field(default=None, serialization_alias="outlineColor")
    outline_width: Optional[int] = Field(default=None, serialization_alias="outlineWidth")
    position: Optional[str] = None


class RemotionCaptionCue(BaseModel):
    """Caption event converted to discrete Remotion frames."""
    model_config = ConfigDict(frozen=True)

    id: str
    start_frame: int = Field(serialization_alias="startFrame", ge=0)
    end_frame: int = Field(serialization_alias="endFrame", ge=0)
    text: str
    highlight_word: Optional[str] = Field(default=None, serialization_alias="highlightWord")
    words: List[RemotionWordCue] = Field(default_factory=list)
    style: Optional[RemotionCaptionStyle] = None


class RemotionCompositionSettings(BaseModel):
    """Global Remotion composition properties."""
    model_config = ConfigDict(frozen=True)

    width: int
    height: int
    fps: float
    duration_in_frames: int = Field(serialization_alias="durationInFrames")
    duration_in_seconds: float = Field(serialization_alias="durationInSeconds")


class RemotionMediaReference(BaseModel):
    """Resolved media reference metadata with frame duration."""
    model_config = ConfigDict(frozen=True)

    media_id: str = Field(serialization_alias="mediaId")
    file_path: str = Field(serialization_alias="filePath")
    file_name: str = Field(serialization_alias="fileName")
    duration_seconds: float = Field(serialization_alias="durationSeconds")
    duration_frames: int = Field(serialization_alias="durationFrames")
    has_video: bool = Field(serialization_alias="hasVideo")
    has_audio: bool = Field(serialization_alias="hasAudio")
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None


class RemotionClipItem(BaseModel):
    """Visual clip placement mapped to Remotion frames."""
    model_config = ConfigDict(frozen=True)

    id: str
    media_id: str = Field(serialization_alias="mediaId")
    source_in_frame: int = Field(serialization_alias="sourceInFrame")
    source_out_frame: int = Field(serialization_alias="sourceOutFrame")
    timeline_start_frame: int = Field(serialization_alias="timelineStartFrame")
    timeline_end_frame: int = Field(serialization_alias="timelineEndFrame")
    duration_frames: int = Field(serialization_alias="durationFrames")
    track: str
    speed: float


class RemotionAudioItem(BaseModel):
    """Audio element placement mapped to Remotion frames."""
    model_config = ConfigDict(frozen=True)

    id: str
    media_id: str = Field(serialization_alias="mediaId")
    source_in_frame: int = Field(serialization_alias="sourceInFrame")
    source_out_frame: int = Field(serialization_alias="sourceOutFrame")
    timeline_start_frame: int = Field(serialization_alias="timelineStartFrame")
    timeline_end_frame: int = Field(serialization_alias="timelineEndFrame")
    duration_frames: int = Field(serialization_alias="durationFrames")
    track: str
    gain_db: float = Field(serialization_alias="gainDb")


class RemotionManifest(BaseModel):
    """
    Complete Remotion composition manifest.
    Contains both top-level VerticalPromoProps fields and comprehensive timeline data.
    """
    model_config = ConfigDict(frozen=True)

    schema_version: str = Field(default="1.0.0", serialization_alias="schemaVersion")
    plan_id: str = Field(serialization_alias="planId")
    title: str
    subtitle: str
    brand_tag: str = Field(serialization_alias="brandTag")
    primary_color: str = Field(serialization_alias="primaryColor")
    secondary_color: str = Field(serialization_alias="secondaryColor")
    duration_in_frames: int = Field(serialization_alias="durationInFrames")
    settings: RemotionCompositionSettings
    media_references: Dict[str, RemotionMediaReference] = Field(
        default_factory=dict, serialization_alias="mediaReferences"
    )
    clips: List[RemotionClipItem] = Field(default_factory=list)
    audio_tracks: List[RemotionAudioItem] = Field(
        default_factory=list, serialization_alias="audioTracks"
    )
    captions: List[RemotionCaptionCue] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RemotionExportResult(BaseModel):
    """Result of exporting an EditPlan to a Remotion JSON manifest."""
    model_config = ConfigDict(frozen=True)

    manifest_path: Path
    plan_id: str
    title: str
    duration_seconds: float
    duration_frames: int
    caption_count: int
    clip_count: int
    audio_track_count: int
    warnings: List[RemotionExportWarning] = Field(default_factory=list)


def seconds_to_frames(seconds: float, fps: float) -> int:
    """
    Convert a floating-point time in seconds to a discrete Remotion frame count.

    Rounding Rule:
    - Uses half-to-even / nearest integer rounding: `int(round(seconds * fps))`.
    - Clamped to non-negative integers: `max(0, ...)`.
    """
    if not math.isfinite(seconds) or math.isnan(seconds):
        raise RemotionValidationError(f"Cannot convert non-finite time value {seconds} to frames.")
    return max(0, int(round(seconds * fps)))


class RemotionManifestBuilder:
    """
    Compiles an EditPlan into a RemotionManifest model and serializes to JSON.
    """

    def __init__(self, plan: EditPlan, validate_media: bool = True):
        self.plan = plan.with_deterministic_order()
        self.validate_media = validate_media
        self._warnings: List[RemotionExportWarning] = []

    def validate_preflight(self) -> None:
        """
        Validate EditPlan integrity for Remotion export.
        Raises RemotionValidationError or RemotionMediaNotFoundError.
        """
        if not self.plan.clips and not self.plan.audio_tracks and not self.plan.captions:
            raise RemotionValidationError(
                "Cannot export empty EditPlan with zero clips, zero audio tracks, and zero captions."
            )

        if self.plan.settings.fps <= 0 or not math.isfinite(self.plan.settings.fps):
            raise RemotionValidationError(f"Invalid timeline FPS: {self.plan.settings.fps}")

        if (
            self.plan.settings.target_resolution.width <= 0
            or self.plan.settings.target_resolution.height <= 0
        ):
            raise RemotionValidationError(
                f"Invalid resolution: {self.plan.settings.target_resolution.width}x"
                f"{self.plan.settings.target_resolution.height}"
            )

        # Check media reference registration
        for clip in self.plan.clips:
            if clip.media_id not in self.plan.media_references:
                raise RemotionValidationError(
                    f"Clip '{clip.id}' references unregistered media_id '{clip.media_id}'."
                )

        for audio in self.plan.audio_tracks:
            if audio.media_id not in self.plan.media_references:
                raise RemotionValidationError(
                    f"Audio '{audio.id}' references unregistered media_id '{audio.media_id}'."
                )

        # Check physical file existence if validate_media is True
        if self.validate_media:
            for mid, ref in sorted(self.plan.media_references.items()):
                resolved = Path(ref.file_path).resolve()
                if not resolved.exists() or not resolved.is_file():
                    raise RemotionMediaNotFoundError(
                        media_id=mid,
                        file_path=resolved,
                        message=(
                            f"Preflight validation failed: media file for '{mid}' not found on disk at: '{resolved}'. "
                            "Ensure the media was ingested or check the path in media_references."
                        ),
                    )

    def collect_warnings(self) -> List[RemotionExportWarning]:
        """
        Inspect the EditPlan and collect warnings for features not faithfully
        rendered by the current Remotion composition template.
        """
        warnings: List[RemotionExportWarning] = []

        # 1. Video clips in overlay template
        if self.plan.clips:
            warnings.append(
                RemotionExportWarning(
                    code="VIDEO_CLIPS_NOT_RENDERED",
                    message=(
                        f"The existing Remotion composition ('VerticalPromo') is designed as a motion graphics "
                        f"overlay layer (animated background, title card, kinetic subtitles). The {len(self.plan.clips)} "
                        "video clip(s) in 'clips' are serialized in the manifest but will not be decoded as raw video "
                        "frames by this template unless a video track composition component is configured."
                    ),
                    details={"clip_count": len(self.plan.clips)},
                )
            )

        # 2. Clip speed changes
        for clip in self.plan.clips:
            if abs(clip.speed - 1.0) > 0.001:
                warnings.append(
                    RemotionExportWarning(
                        code="CLIP_SPEED_MODIFIED",
                        message=(
                            f"Clip '{clip.id}' specifies speed multiplier {clip.speed}x. Remotion overlay "
                            "template does not perform video speed manipulation."
                        ),
                        details={"clip_id": clip.id, "speed": clip.speed},
                    )
                )

        # 3. Audio fades
        for audio in self.plan.audio_tracks:
            if audio.fade and (audio.fade.fade_in_seconds > 0.0 or audio.fade.fade_out_seconds > 0.0):
                warnings.append(
                    RemotionExportWarning(
                        code="AUDIO_FADE_IGNORED",
                        message=(
                            f"Audio track '{audio.id}' specifies fade transitions "
                            f"(in={audio.fade.fade_in_seconds}s, out={audio.fade.fade_out_seconds}s). "
                            "Remotion overlay template does not apply audio fade curves."
                        ),
                        details={"audio_id": audio.id},
                    )
                )

        # 4. Audio ducking
        for audio in self.plan.audio_tracks:
            if audio.ducking_envelope:
                warnings.append(
                    RemotionExportWarning(
                        code="AUDIO_DUCKING_IGNORED",
                        message=(
                            f"Audio track '{audio.id}' specifies dynamic audio ducking. Remotion template "
                            "does not apply ducking envelopes."
                        ),
                        details={"audio_id": audio.id},
                    )
                )

        # 5. Audio gain
        for audio in self.plan.audio_tracks:
            if abs(audio.gain_db) > 0.05:
                warnings.append(
                    RemotionExportWarning(
                        code="AUDIO_GAIN_IGNORED",
                        message=(
                            f"Audio track '{audio.id}' specifies gain of {audio.gain_db} dB. Remotion template "
                            "does not apply volume attenuation."
                        ),
                        details={"audio_id": audio.id, "gain_db": audio.gain_db},
                    )
                )

        # 6. Empty captions
        if not self.plan.captions:
            warnings.append(
                RemotionExportWarning(
                    code="EMPTY_CAPTIONS",
                    message=(
                        "EditPlan contains zero caption cues. Remotion composition will render background "
                        "and title card without subtitle cues."
                    ),
                    details={},
                )
            )

        # 7. Overlapping captions
        sorted_captions = sorted(self.plan.captions, key=lambda c: c.timeline_start)
        for i in range(1, len(sorted_captions)):
            prev_cap = sorted_captions[i - 1]
            curr_cap = sorted_captions[i]
            if curr_cap.timeline_start < prev_cap.timeline_end:
                warnings.append(
                    RemotionExportWarning(
                        code="OVERLAPPING_CAPTIONS",
                        message=(
                            f"Caption cues '{prev_cap.id}' and '{curr_cap.id}' overlap in time on the timeline "
                            f"([{prev_cap.timeline_start}s -> {prev_cap.timeline_end}s] vs "
                            f"[{curr_cap.timeline_start}s -> {curr_cap.timeline_end}s]). Remotion KineticCaption "
                            "only displays one active cue at any given frame; the subsequent cue may be masked."
                        ),
                        details={
                            "first_cue_id": prev_cap.id,
                            "second_cue_id": curr_cap.id,
                            "overlap_seconds": round(prev_cap.timeline_end - curr_cap.timeline_start, 4),
                        },
                    )
                )

        return warnings

    def build_manifest(self) -> RemotionManifest:
        """
        Transform the EditPlan into a strongly validated RemotionManifest model.
        """
        self.validate_preflight()
        self._warnings = self.collect_warnings()

        settings = self.plan.settings
        fps = settings.fps

        # Determine total duration: if clips/audio present, use timeline duration;
        # if caption-only motion graphics plan, derive duration from caption endpoints.
        endpoints = [0.0]
        if self.plan.clips:
            endpoints.extend(clip.timeline_end for clip in self.plan.clips)
        if self.plan.audio_tracks:
            endpoints.extend(audio.timeline_end for audio in self.plan.audio_tracks)
        if not self.plan.clips and not self.plan.audio_tracks and self.plan.captions:
            endpoints.extend(cap.timeline_end for cap in self.plan.captions)

        total_duration_seconds = round(max(endpoints), 4)
        total_duration_frames = settings.seconds_to_frames(total_duration_seconds)

        # Composition Settings
        comp_settings = RemotionCompositionSettings(
            width=settings.target_resolution.width,
            height=settings.target_resolution.height,
            fps=fps,
            duration_in_frames=total_duration_frames,
            duration_in_seconds=total_duration_seconds,
        )

        # Media References
        remotion_media_refs: Dict[str, RemotionMediaReference] = {}
        for mid, ref in sorted(self.plan.media_references.items()):
            resolved_path = Path(ref.file_path).resolve().as_posix()
            remotion_media_refs[mid] = RemotionMediaReference(
                media_id=ref.media_id,
                file_path=resolved_path,
                file_name=ref.file_name,
                duration_seconds=ref.duration_seconds,
                duration_frames=seconds_to_frames(ref.duration_seconds, fps),
                has_video=ref.has_video,
                has_audio=ref.has_audio,
                width=ref.width,
                height=ref.height,
                fps=ref.fps,
            )

        # Clips
        remotion_clips: List[RemotionClipItem] = []
        for clip in sorted(self.plan.clips, key=lambda c: (c.timeline_start, c.track, c.id)):
            start_frame = seconds_to_frames(clip.timeline_start, fps)
            duration_frames = max(1, seconds_to_frames(clip.duration, fps))
            end_frame = start_frame + duration_frames
            in_frame = seconds_to_frames(clip.source_in, fps)
            out_frame = in_frame + duration_frames

            remotion_clips.append(
                RemotionClipItem(
                    id=clip.id,
                    media_id=clip.media_id,
                    source_in_frame=in_frame,
                    source_out_frame=out_frame,
                    timeline_start_frame=start_frame,
                    timeline_end_frame=end_frame,
                    duration_frames=duration_frames,
                    track=clip.track,
                    speed=clip.speed,
                )
            )

        # Audio Tracks
        remotion_audio: List[RemotionAudioItem] = []
        for audio in sorted(self.plan.audio_tracks, key=lambda a: (a.timeline_start, a.track, a.id)):
            start_frame = seconds_to_frames(audio.timeline_start, fps)
            duration_frames = max(1, seconds_to_frames(audio.duration, fps))
            end_frame = start_frame + duration_frames
            in_frame = seconds_to_frames(audio.source_in, fps)
            out_frame = in_frame + duration_frames

            remotion_audio.append(
                RemotionAudioItem(
                    id=audio.id,
                    media_id=audio.media_id,
                    source_in_frame=in_frame,
                    source_out_frame=out_frame,
                    timeline_start_frame=start_frame,
                    timeline_end_frame=end_frame,
                    duration_frames=duration_frames,
                    track=audio.track,
                    gain_db=audio.gain_db,
                )
            )

        # Captions
        remotion_captions: List[RemotionCaptionCue] = []
        for cap in sorted(self.plan.captions, key=lambda c: (c.timeline_start, c.id)):
            start_frame = seconds_to_frames(cap.timeline_start, fps)
            end_frame = seconds_to_frames(cap.timeline_end, fps)
            if end_frame <= start_frame and cap.timeline_end > cap.timeline_start:
                end_frame = start_frame + 1

            # Word cues
            words: List[RemotionWordCue] = []
            for w in cap.words:
                w_start = seconds_to_frames(w.start, fps)
                w_end = seconds_to_frames(w.end, fps)
                if w_end < w_start:
                    w_end = w_start
                words.append(
                    RemotionWordCue(
                        word=w.word,
                        start_frame=w_start,
                        end_frame=w_end,
                        probability=w.probability,
                    )
                )

            # Style
            style: Optional[RemotionCaptionStyle] = None
            if cap.style:
                style = RemotionCaptionStyle(
                    font_family=cap.style.font_family,
                    font_size=cap.style.font_size_pt,
                    primary_color=cap.style.primary_color,
                    highlight_color=cap.style.highlight_color,
                    outline_color=cap.style.outline_color,
                    outline_width=cap.style.outline_width_px,
                    position=cap.style.position,
                )

            remotion_captions.append(
                RemotionCaptionCue(
                    id=cap.id,
                    start_frame=start_frame,
                    end_frame=end_frame,
                    text=cap.text,
                    highlight_word=cap.highlight_word,
                    words=words,
                    style=style,
                )
            )

        # Extract top-level branding & metadata
        meta = self.plan.metadata or {}
        title = self.plan.title or "AI VIDEO STUDIO"
        subtitle = str(meta.get("subtitle", "Decoupled NLE & Motion Engine"))
        brand_tag = str(meta.get("brand_tag", "AI VIDEO STUDIO"))
        primary_color = str(meta.get("primary_color", "#6366F1"))
        secondary_color = str(meta.get("secondary_color", "#EC4899"))

        return RemotionManifest(
            schema_version="1.0.0",
            plan_id=self.plan.plan_id,
            title=title,
            subtitle=subtitle,
            brand_tag=brand_tag,
            primary_color=primary_color,
            secondary_color=secondary_color,
            duration_in_frames=total_duration_frames,
            settings=comp_settings,
            media_references=remotion_media_refs,
            clips=remotion_clips,
            audio_tracks=remotion_audio,
            captions=remotion_captions,
            metadata=meta,
        )

    def to_json_string(self) -> str:
        """
        Serialize manifest into a deterministic, indented JSON string matching TypeScript types.
        """
        manifest = self.build_manifest()
        # by_alias=True ensures camelCase keys matching Remotion TypeScript interfaces
        data = manifest.model_dump(by_alias=True)
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    def export(self, output_path: Union[str, Path]) -> RemotionExportResult:
        """
        Export manifest to a JSON file on disk.
        """
        out_file = Path(output_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        json_str = self.to_json_string()
        out_file.write_text(json_str, encoding="utf-8", newline="\n")

        manifest = self.build_manifest()
        return RemotionExportResult(
            manifest_path=out_file,
            plan_id=manifest.plan_id,
            title=manifest.title,
            duration_seconds=manifest.settings.duration_in_seconds,
            duration_frames=manifest.settings.duration_in_frames,
            caption_count=len(manifest.captions),
            clip_count=len(manifest.clips),
            audio_track_count=len(manifest.audio_tracks),
            warnings=list(self._warnings),
        )


def build_remotion_manifest(
    plan: EditPlan, validate_media: bool = True
) -> Tuple[RemotionManifest, List[RemotionExportWarning]]:
    """
    Convenience function: transform an EditPlan into a RemotionManifest and warning list.
    """
    builder = RemotionManifestBuilder(plan=plan, validate_media=validate_media)
    manifest = builder.build_manifest()
    return (manifest, builder.collect_warnings())


def export_remotion_manifest(
    plan: EditPlan, output_path: Union[str, Path], validate_media: bool = True
) -> RemotionExportResult:
    """
    Convenience function: transform an EditPlan and save as a Remotion JSON manifest on disk.
    """
    builder = RemotionManifestBuilder(plan=plan, validate_media=validate_media)
    return builder.export(output_path=output_path)
