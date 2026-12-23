"""
core.exporters.fcp7_xml_builder — Canonical EditPlan to Final Cut Pro 7 XML Exporter

Transforms an EditPlan (canonical timeline manifest) into deterministic, well-formed
Final Cut Pro 7 XML (xmeml version="4") suitable for native import into Adobe Premiere Pro 2025.

Key Features & Guarantees:
- Strict zero-destruction of source media.
- Multi-track visual (V1, V2, ...) and audio (A1, A2, ...) sequencing.
- Frame-accurate conversion using EditPlan TimelineSettings (seconds -> discrete frames).
- Windows file path formatting: `file://localhost/D:/...` with unencoded drive colon and
  proper percent-encoding of spaces/special characters, preventing Premiere 2025 'Media Offline'
  and 60s background locator search delay.
- Preflight validation of source media existence on disk (raises ExportMediaNotFoundError).
- Explicit reporting of unsupported features (captions, speed changes, audio fades/ducking)
  as structured FCP7ExportWarning objects without silent data loss.
- Deterministic, byte-reproducible XML output.
"""

import math
import re
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from pydantic import BaseModel, ConfigDict, Field

from core.timeline.models import (
    AudioTrackPlan,
    ClipPlan,
    EditPlan,
    MediaReference,
    TimelineSettings,
)


class FCP7ExportError(Exception):
    """Base exception for FCP7 XML exporter failures."""
    pass


class ExportMediaNotFoundError(FCP7ExportError):
    """Raised when one or more media files referenced by the EditPlan do not exist on disk."""

    def __init__(self, media_id: str, file_path: Path, message: Optional[str] = None):
        self.media_id = media_id
        self.file_path = file_path
        msg = message or (
            f"Media file for asset '{media_id}' was not found on disk at: {file_path}. "
            "Please verify that the file exists and that the path in media_references is correct."
        )
        super().__init__(msg)


class ExportValidationError(FCP7ExportError):
    """Raised when an EditPlan fails validation criteria required for FCP7 export."""
    pass


class FCP7ExportWarning(BaseModel):
    """Structured notification for EditPlan features not faithfully representable in FCP7 XML."""
    model_config = ConfigDict(frozen=True)

    code: str = Field(description="Unique machine-readable warning identifier (e.g. UNSUPPORTED_CAPTIONS)")
    message: str = Field(description="Human-readable warning explanation")
    details: Dict[str, Any] = Field(default_factory=dict, description="Contextual metadata for the warning")


class FCP7ExportResult(BaseModel):
    """Result of an FCP7 XML export operation."""
    model_config = ConfigDict(frozen=True)

    xml_path: Path = Field(description="Absolute path to the exported XML document")
    sequence_name: str = Field(description="Name of the generated sequence")
    total_duration_seconds: float = Field(ge=0.0)
    total_duration_frames: int = Field(ge=0)
    video_track_count: int = Field(ge=0)
    audio_track_count: int = Field(ge=0)
    video_clip_count: int = Field(ge=0)
    audio_clip_count: int = Field(ge=0)
    warnings: List[FCP7ExportWarning] = Field(default_factory=list)


def format_fcp7_pathurl(file_path: Union[str, Path]) -> str:
    """
    Format a local filesystem path into an FCP7 XML file URL compatible with Premiere Pro 2025.

    Premiere Pro 2025 on Windows requires:
    1. Scheme: 'file://localhost/' (RFC 8089 'file:///' triggers immediate Media Offline).
    2. Unencoded drive colon: 'D:/...' (encoding colon as 'D%3a' triggers a 30-60s MediaFinder delay).
    3. Proper percent-encoding for spaces and special characters.

    Examples:
        Windows: 'D:/Folder/video.mp4' -> 'file://localhost/D:/Folder/video.mp4'
        Windows: 'D:/My Videos/clip 1.mp4' -> 'file://localhost/D:/My%20Videos/clip%201.mp4'
        POSIX:   '/home/user/video.mp4' -> 'file://localhost/home/user/video.mp4'
    """
    path = Path(file_path).resolve()
    posix_path = path.as_posix()

    # Percent-encode characters, preserving drive colons (:) and directory separators (/)
    encoded = urllib.parse.quote(posix_path, safe=":/")

    if encoded.startswith("/"):
        return f"file://localhost{encoded}"
    else:
        return f"file://localhost/{encoded}"


def get_fcp7_rate_info(fps: float) -> Tuple[int, str]:
    """
    Determine the FCP7 XML timebase integer and NTSC boolean flag ("TRUE" / "FALSE").

    Standard NTSC mappings:
    - 23.976 / 23.98 fps -> (24, "TRUE")
    - 29.97 fps -> (30, "TRUE")
    - 59.94 fps -> (60, "TRUE")

    Integer mappings:
    - 24.0 fps -> (24, "FALSE")
    - 25.0 fps -> (25, "FALSE")
    - 30.0 fps -> (30, "FALSE")
    - 50.0 fps -> (50, "FALSE")
    - 60.0 fps -> (60, "FALSE")
    """
    if not math.isfinite(fps) or fps <= 0.0:
        raise ExportValidationError(f"Invalid frame rate: {fps}")

    # Check common NTSC fractional rates
    if abs(fps - 29.97) < 0.01 or abs(fps - (30.0 * 1000.0 / 1001.0)) < 0.01:
        return (30, "TRUE")
    if abs(fps - 23.976) < 0.01 or abs(fps - (24.0 * 1000.0 / 1001.0)) < 0.01:
        return (24, "TRUE")
    if abs(fps - 59.94) < 0.01 or abs(fps - (60.0 * 1000.0 / 1001.0)) < 0.01:
        return (60, "TRUE")

    # Standard integer rates or other rates
    rounded = int(round(fps))
    return (rounded, "FALSE")


def _natural_track_sort_key(track_name: str) -> Tuple[int, str]:
    """Sort track names naturally (e.g. V1, V2, V10 or A1, A2, A10)."""
    digits = "".join(ch for ch in track_name if ch.isdigit())
    if digits:
        return (int(digits), track_name)
    return (999, track_name)


class FCP7XMLBuilder:
    """
    Builder that compiles an EditPlan into an FCP7 XML ElementTree document.
    """

    def __init__(self, plan: EditPlan, validate_media: bool = True):
        self.plan = plan.with_deterministic_order()
        self.validate_media = validate_media
        self._warnings: List[FCP7ExportWarning] = []

    def validate_preflight(self) -> None:
        """
        Validate EditPlan integrity and confirm that referenced media files exist on disk.
        Raises ExportValidationError or ExportMediaNotFoundError.
        """
        if not self.plan.clips and not self.plan.audio_tracks:
            raise ExportValidationError(
                "Cannot export empty EditPlan with zero video clips and zero audio tracks."
            )

        if self.plan.settings.fps <= 0:
            raise ExportValidationError(f"Invalid timeline FPS: {self.plan.settings.fps}")

        if (
            self.plan.settings.target_resolution.width <= 0
            or self.plan.settings.target_resolution.height <= 0
        ):
            raise ExportValidationError(
                f"Invalid resolution: {self.plan.settings.target_resolution.width}x"
                f"{self.plan.settings.target_resolution.height}"
            )

        # Confirm media references are registered
        for clip in self.plan.clips:
            if clip.media_id not in self.plan.media_references:
                raise ExportValidationError(
                    f"Clip '{clip.id}' references unregistered media_id '{clip.media_id}'."
                )

        for audio in self.plan.audio_tracks:
            if audio.media_id not in self.plan.media_references:
                raise ExportValidationError(
                    f"Audio '{audio.id}' references unregistered media_id '{audio.media_id}'."
                )

        # Confirm physical existence on disk if validate_media is True
        if self.validate_media:
            for mid, ref in sorted(self.plan.media_references.items()):
                resolved = Path(ref.file_path).resolve()
                if not resolved.exists() or not resolved.is_file():
                    raise ExportMediaNotFoundError(
                        media_id=mid,
                        file_path=resolved,
                        message=(
                            f"Preflight check failed: media file for '{mid}' not found on disk at: '{resolved}'. "
                            "Ensure the media was ingested or check the path in media_references."
                        ),
                    )

    def collect_warnings(self) -> List[FCP7ExportWarning]:
        """
        Inspect EditPlan features and collect warnings for elements that cannot be
        faithfully represented in standard FCP7 XML interchange.
        """
        warnings: List[FCP7ExportWarning] = []

        # 1. Kinetic captions
        if self.plan.captions:
            warnings.append(
                FCP7ExportWarning(
                    code="UNSUPPORTED_CAPTIONS",
                    message=(
                        f"FCP7 XML format cannot represent kinetic typography or animated captions "
                        f"({len(self.plan.captions)} caption cue(s) present). "
                        "Captions should be rendered via the Remotion overlay pipeline."
                    ),
                    details={"caption_count": len(self.plan.captions)},
                )
            )

        # 2. Clip speed changes
        for clip in self.plan.clips:
            if abs(clip.speed - 1.0) > 0.001:
                warnings.append(
                    FCP7ExportWarning(
                        code="CLIP_SPEED_MODIFIED",
                        message=(
                            f"Clip '{clip.id}' specifies speed multiplier {clip.speed}x. "
                            "FCP7 XML interchange maps timeline duration and source range, but "
                            "time-remapping may require manual verification in Premiere Pro."
                        ),
                        details={"clip_id": clip.id, "speed": clip.speed},
                    )
                )

        # 3. Audio fades
        for audio in self.plan.audio_tracks:
            if audio.fade and (audio.fade.fade_in_seconds > 0.0 or audio.fade.fade_out_seconds > 0.0):
                warnings.append(
                    FCP7ExportWarning(
                        code="AUDIO_FADE_IGNORED",
                        message=(
                            f"Audio clip '{audio.id}' specifies fade transitions "
                            f"(in={audio.fade.fade_in_seconds}s, out={audio.fade.fade_out_seconds}s). "
                            "FCP7 XML interchange does not preserve fade envelopes; adjust volume keyframes in Premiere Pro."
                        ),
                        details={
                            "audio_id": audio.id,
                            "fade_in_seconds": audio.fade.fade_in_seconds,
                            "fade_out_seconds": audio.fade.fade_out_seconds,
                        },
                    )
                )

        # 4. Audio ducking
        for audio in self.plan.audio_tracks:
            if audio.ducking_envelope:
                warnings.append(
                    FCP7ExportWarning(
                        code="AUDIO_DUCKING_IGNORED",
                        message=(
                            f"Audio clip '{audio.id}' specifies dynamic audio ducking. "
                            "FCP7 XML does not represent ducking envelopes; configure Essential Sound in Premiere Pro."
                        ),
                        details={"audio_id": audio.id},
                    )
                )

        # 5. Non-unity audio gain
        for audio in self.plan.audio_tracks:
            if abs(audio.gain_db) > 0.05:
                warnings.append(
                    FCP7ExportWarning(
                        code="AUDIO_GAIN_APPROXIMATED",
                        message=(
                            f"Audio clip '{audio.id}' specifies gain of {audio.gain_db} dB. "
                            "FCP7 XML export sets unity gain (0 dB); adjust audio volume in Premiere Pro mixer."
                        ),
                        details={"audio_id": audio.id, "gain_db": audio.gain_db},
                    )
                )

        # 6. Overlapping items on the same video track
        video_track_groups: Dict[str, List[ClipPlan]] = {}
        for clip in self.plan.clips:
            video_track_groups.setdefault(clip.track, []).append(clip)

        for track_name, clips in video_track_groups.items():
            sorted_clips = sorted(clips, key=lambda c: c.timeline_start)
            for i in range(1, len(sorted_clips)):
                prev_clip = sorted_clips[i - 1]
                curr_clip = sorted_clips[i]
                if curr_clip.timeline_start < prev_clip.timeline_end:
                    warnings.append(
                        FCP7ExportWarning(
                            code="OVERLAPPING_CLIPS_ON_SAME_TRACK",
                            message=(
                                f"Clips '{prev_clip.id}' and '{curr_clip.id}' overlap in time on track '{track_name}'. "
                                "In FCP7 XML, simultaneous visual layers should be placed on separate tracks (e.g. V1 and V2)."
                            ),
                            details={
                                "track": track_name,
                                "first_clip_id": prev_clip.id,
                                "second_clip_id": curr_clip.id,
                                "overlap_seconds": round(prev_clip.timeline_end - curr_clip.timeline_start, 4),
                            },
                        )
                    )

        # 7. Overlapping items on the same audio track
        audio_track_groups: Dict[str, List[AudioTrackPlan]] = {}
        for audio in self.plan.audio_tracks:
            audio_track_groups.setdefault(audio.track, []).append(audio)

        for track_name, audios in audio_track_groups.items():
            sorted_audios = sorted(audios, key=lambda a: a.timeline_start)
            for i in range(1, len(sorted_audios)):
                prev_audio = sorted_audios[i - 1]
                curr_audio = sorted_audios[i]
                if curr_audio.timeline_start < prev_audio.timeline_end:
                    warnings.append(
                        FCP7ExportWarning(
                            code="OVERLAPPING_AUDIO_ON_SAME_TRACK",
                            message=(
                                f"Audio clips '{prev_audio.id}' and '{curr_audio.id}' overlap in time on track '{track_name}'. "
                                "Consider placing simultaneous audio elements on separate tracks (e.g. A1 and A2)."
                            ),
                            details={
                                "track": track_name,
                                "first_audio_id": prev_audio.id,
                                "second_audio_id": curr_audio.id,
                                "overlap_seconds": round(prev_audio.timeline_end - curr_audio.timeline_start, 4),
                            },
                        )
                    )

        return warnings

    def build_tree(self) -> ET.Element:
        """
        Assemble and return the complete <xmeml version="4"> ElementTree root.
        """
        self.validate_preflight()
        self._warnings = self.collect_warnings()

        settings = self.plan.settings
        fps = settings.fps
        timebase, ntsc_str = get_fcp7_rate_info(fps)
        total_duration_frames = self.plan.total_duration_frames
        sequence_name = self.plan.title or "AI_Studio_Sequence"

        # Deterministic sequential file IDs: file-1, file-2, ...
        sorted_media_ids = sorted(self.plan.media_references.keys())
        media_id_to_file_id: Dict[str, str] = {
            mid: f"file-{i + 1}" for i, mid in enumerate(sorted_media_ids)
        }
        defined_file_ids: Set[str] = set()

        # Root: <xmeml version="4">
        root = ET.Element("xmeml", version="4")
        project = ET.SubElement(root, "project")
        ET.SubElement(project, "name").text = sequence_name
        children = ET.SubElement(project, "children")

        sequence = ET.SubElement(children, "sequence", id="sequence-1")
        media_elem = ET.SubElement(sequence, "media")

        # ---------------- VIDEO SECTION ----------------
        video_elem = ET.SubElement(media_elem, "video")
        format_elem = ET.SubElement(video_elem, "format")
        sc_elem = ET.SubElement(format_elem, "samplecharacteristics")
        ET.SubElement(sc_elem, "anamorphic").text = "FALSE"
        ET.SubElement(sc_elem, "height").text = str(settings.target_resolution.height)
        ET.SubElement(sc_elem, "pixelaspectratio").text = "square"
        ET.SubElement(sc_elem, "width").text = str(settings.target_resolution.width)

        # Group video clips by track
        video_tracks_map: Dict[str, List[ClipPlan]] = {}
        for clip in self.plan.clips:
            video_tracks_map.setdefault(clip.track, []).append(clip)

        sorted_video_track_names = sorted(video_tracks_map.keys(), key=_natural_track_sort_key)
        clipitem_counter = 1

        if not sorted_video_track_names and self.plan.audio_tracks:
            # Empty video track placeholder if only audio exists
            ET.SubElement(video_elem, "track")
        else:
            for track_name in sorted_video_track_names:
                track_elem = ET.SubElement(video_elem, "track")
                clips_in_track = sorted(video_tracks_map[track_name], key=lambda c: c.timeline_start)

                for clip in clips_in_track:
                    media_ref = self.plan.media_references[clip.media_id]
                    file_id = media_id_to_file_id[clip.media_id]

                    clip_start_frame = settings.seconds_to_frames(clip.timeline_start)
                    clip_duration_frames = settings.seconds_to_frames(clip.duration)
                    clip_end_frame = clip_start_frame + clip_duration_frames
                    clip_in_frame = settings.seconds_to_frames(clip.source_in)
                    clip_out_frame = clip_in_frame + clip_duration_frames

                    clipitem = ET.SubElement(
                        track_elem,
                        "clipitem",
                        frameBlend="FALSE",
                        id=f"clipitem-{clipitem_counter}",
                    )
                    clipitem_counter += 1

                    # <file> definition
                    file_elem = self._build_file_element(
                        file_id=file_id,
                        media_ref=media_ref,
                        timebase=timebase,
                        ntsc_str=ntsc_str,
                        settings=settings,
                        defined_file_ids=defined_file_ids,
                    )
                    clipitem.append(file_elem)

                    ET.SubElement(clipitem, "name").text = clip.id

                    clip_rate = ET.SubElement(clipitem, "rate")
                    ET.SubElement(clip_rate, "timebase").text = str(timebase)
                    ET.SubElement(clip_rate, "ntsc").text = ntsc_str

                    ET.SubElement(clipitem, "duration").text = str(clip_duration_frames)
                    ET.SubElement(clipitem, "start").text = str(clip_start_frame)
                    ET.SubElement(clipitem, "end").text = str(clip_end_frame)
                    ET.SubElement(clipitem, "in").text = str(clip_in_frame)
                    ET.SubElement(clipitem, "out").text = str(clip_out_frame)

        # ---------------- AUDIO SECTION ----------------
        audio_elem = ET.SubElement(media_elem, "audio")

        audio_tracks_map: Dict[str, List[AudioTrackPlan]] = {}
        for audio in self.plan.audio_tracks:
            audio_tracks_map.setdefault(audio.track, []).append(audio)

        sorted_audio_track_names = sorted(audio_tracks_map.keys(), key=_natural_track_sort_key)

        for track_name in sorted_audio_track_names:
            track_elem = ET.SubElement(audio_elem, "track")
            audios_in_track = sorted(audio_tracks_map[track_name], key=lambda a: a.timeline_start)

            for audio in audios_in_track:
                media_ref = self.plan.media_references[audio.media_id]
                file_id = media_id_to_file_id[audio.media_id]

                audio_start_frame = settings.seconds_to_frames(audio.timeline_start)
                audio_duration_frames = settings.seconds_to_frames(audio.duration)
                audio_end_frame = audio_start_frame + audio_duration_frames
                audio_in_frame = settings.seconds_to_frames(audio.source_in)
                audio_out_frame = audio_in_frame + audio_duration_frames

                clipitem = ET.SubElement(
                    track_elem,
                    "clipitem",
                    frameBlend="FALSE",
                    id=f"clipitem-{clipitem_counter}",
                )
                clipitem_counter += 1

                file_elem = self._build_file_element(
                    file_id=file_id,
                    media_ref=media_ref,
                    timebase=timebase,
                    ntsc_str=ntsc_str,
                    settings=settings,
                    defined_file_ids=defined_file_ids,
                )
                clipitem.append(file_elem)

                ET.SubElement(clipitem, "name").text = audio.id

                clip_rate = ET.SubElement(clipitem, "rate")
                ET.SubElement(clip_rate, "timebase").text = str(timebase)
                ET.SubElement(clip_rate, "ntsc").text = ntsc_str

                ET.SubElement(clipitem, "duration").text = str(audio_duration_frames)
                ET.SubElement(clipitem, "start").text = str(audio_start_frame)
                ET.SubElement(clipitem, "end").text = str(audio_end_frame)
                ET.SubElement(clipitem, "in").text = str(audio_in_frame)
                ET.SubElement(clipitem, "out").text = str(audio_out_frame)

        # ---------------- SEQUENCE TAIL ----------------
        ET.SubElement(sequence, "name").text = sequence_name
        ET.SubElement(sequence, "duration").text = str(total_duration_frames)

        seq_rate = ET.SubElement(sequence, "rate")
        ET.SubElement(seq_rate, "timebase").text = str(timebase)
        ET.SubElement(seq_rate, "ntsc").text = ntsc_str

        seq_tc = ET.SubElement(sequence, "timecode")
        tc_rate = ET.SubElement(seq_tc, "rate")
        ET.SubElement(tc_rate, "timebase").text = str(timebase)
        ET.SubElement(tc_rate, "ntsc").text = ntsc_str
        ET.SubElement(seq_tc, "string").text = "00:00:00:00"
        ET.SubElement(seq_tc, "frame").text = "0"
        ET.SubElement(seq_tc, "displayformat").text = "DF" if ntsc_str == "TRUE" else "NDF"

        return root

    def _build_file_element(
        self,
        file_id: str,
        media_ref: MediaReference,
        timebase: int,
        ntsc_str: str,
        settings: TimelineSettings,
        defined_file_ids: Set[str],
    ) -> ET.Element:
        """
        Build a <file> element. If first time referenced, build complete definition;
        subsequent occurrences emit a shallow reference <file id="..."/>.
        """
        if file_id in defined_file_ids:
            return ET.Element("file", id=file_id)

        file_elem = ET.Element("file", id=file_id)
        pathurl = format_fcp7_pathurl(media_ref.file_path)
        ET.SubElement(file_elem, "pathurl").text = pathurl
        ET.SubElement(file_elem, "name").text = media_ref.file_name

        file_rate = ET.SubElement(file_elem, "rate")
        ET.SubElement(file_rate, "timebase").text = str(timebase)
        ET.SubElement(file_rate, "ntsc").text = ntsc_str

        source_duration_frames = settings.seconds_to_frames(media_ref.duration_seconds)
        ET.SubElement(file_elem, "duration").text = str(source_duration_frames)

        file_tc = ET.SubElement(file_elem, "timecode")
        tc_rate = ET.SubElement(file_tc, "rate")
        ET.SubElement(tc_rate, "timebase").text = str(timebase)
        ET.SubElement(tc_rate, "ntsc").text = ntsc_str
        ET.SubElement(file_tc, "string").text = "00:00:00:00"
        ET.SubElement(file_tc, "frame").text = "0"
        ET.SubElement(file_tc, "displayformat").text = "DF" if ntsc_str == "TRUE" else "NDF"

        media_sub = ET.SubElement(file_elem, "media")
        if media_ref.has_video:
            ET.SubElement(media_sub, "video")
        if media_ref.has_audio:
            ET.SubElement(media_sub, "audio")

        defined_file_ids.add(file_id)
        return file_elem

    def to_xml_string(self) -> str:
        """
        Assemble the tree and serialize to a deterministic, indented XML string.
        """
        root = self.build_tree()
        ET.indent(root, space="    ")
        raw_xml = ET.tostring(root, encoding="utf-8").decode("utf-8")
        # Ensure deterministic single standard declaration header and normalized newlines
        clean_xml = f'<?xml version="1.0" encoding="utf-8"?>\n{raw_xml}\n'
        return clean_xml.replace("\r\n", "\n")

    def export(self, output_path: Union[str, Path]) -> FCP7ExportResult:
        """
        Export the EditPlan to the given destination file path and return FCP7ExportResult.
        """
        out_file = Path(output_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        xml_string = self.to_xml_string()
        out_file.write_text(xml_string, encoding="utf-8", newline="\n")

        # Calculate counts
        video_track_count = len(set(c.track for c in self.plan.clips))
        audio_track_count = len(set(a.track for a in self.plan.audio_tracks))

        return FCP7ExportResult(
            xml_path=out_file,
            sequence_name=self.plan.title or "AI_Studio_Sequence",
            total_duration_seconds=self.plan.total_duration_seconds,
            total_duration_frames=self.plan.total_duration_frames,
            video_track_count=video_track_count,
            audio_track_count=audio_track_count,
            video_clip_count=len(self.plan.clips),
            audio_clip_count=len(self.plan.audio_tracks),
            warnings=list(self._warnings),
        )


def build_fcp7_xml(plan: EditPlan, validate_media: bool = True) -> Tuple[str, List[FCP7ExportWarning]]:
    """
    Convenience function: serialize an EditPlan into an FCP7 XML string and warning list.
    """
    builder = FCP7XMLBuilder(plan=plan, validate_media=validate_media)
    xml_str = builder.to_xml_string()
    return (xml_str, builder.collect_warnings())


def export_fcp7_xml(
    plan: EditPlan,
    output_path: Union[str, Path],
    validate_media: bool = True,
) -> FCP7ExportResult:
    """
    Convenience function: export an EditPlan to an FCP7 XML file on disk.
    """
    builder = FCP7XMLBuilder(plan=plan, validate_media=validate_media)
    return builder.export(output_path=output_path)
