"""
core.exporters.ffmpeg_builder — FFmpeg Filtergraph & CPU MP4 Exporter

Transforms the canonical EditPlan into a safe, deterministic FFmpeg rendering plan
and renders short-form vertical MP4 deliverables using multi-threaded CPU libx264 and AAC.

Key Features & Guarantees:
- Strict zero-destruction of source media (inputs are read-only).
- Existing output protection: rejects overwrites unless caller explicitly opts in (overwrite=True).
- Preflight validation of source media files on disk (MissingMediaError).
- Preflight validation of clip intervals against media durations (InvalidTimeRangeError).
- Safe subprocess execution via argument lists (never raw shell strings).
- Subprocess error handling with captured stderr and exit codes (RenderExecutionError).
- Target geometry scaling with proportional aspect ratio preservation (decrease + pad).
- Audio handling: concatenates source audio or generates silent fallback pads.
- Structured unsupported feature reporting with configurable strict mode (strict=True raises UnsupportedFeatureError; strict=False emits FFmpegRenderWarning).
"""

import json
import math
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from pydantic import BaseModel, ConfigDict, Field

from core.analyzer.probing import probe_media, MediaNotFoundError, CorruptMediaError
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.timeline.models import (
    AudioTrackPlan,
    CaptionCue,
    ClipPlan,
    EditPlan,
    MediaReference,
    OverlayPlan,
    TimelineSettings,
)
from core.timeline.motion import MotionCurve, calculate_continuous_zoom_plan


class FFmpegExportError(Exception):
    """Base exception for FFmpeg exporter failures."""
    pass


class RenderOutputExistsError(FFmpegExportError):
    """Raised when the target output file already exists and overwrite=False."""

    def __init__(self, output_path: Path):
        self.output_path = output_path
        super().__init__(
            f"Render output file already exists at '{output_path}'. "
            "Pass overwrite=True to allow replacing existing render files."
        )


class MissingMediaError(FFmpegExportError):
    """Raised when one or more media files referenced by the EditPlan do not exist on disk."""

    def __init__(self, media_id: str, file_path: Path):
        self.media_id = media_id
        self.file_path = file_path
        super().__init__(
            f"Preflight validation failed: referenced media asset '{media_id}' was not found on disk at: '{file_path}'. "
            "Please ensure the media file was ingested or verify the path in media_references."
        )


class InvalidTimeRangeError(FFmpegExportError):
    """Raised when clip in/out boundaries exceed media duration or are contradictory."""
    pass


class UnsupportedFeatureError(FFmpegExportError):
    """Raised when an EditPlan requires a feature not supported by this initial FFmpeg exporter and strict=True."""

    def __init__(self, feature_code: str, message: str):
        self.feature_code = feature_code
        super().__init__(f"[{feature_code}] {message}")


class RenderExecutionError(FFmpegExportError):
    """Raised when the ffmpeg subprocess terminates with a non-zero exit code."""

    def __init__(self, returncode: int, cmd: List[str], stderr: str):
        self.returncode = returncode
        self.cmd = cmd
        self.stderr = stderr
        # Redact potentially long stderr for clean display
        snippet = stderr[-1200:] if len(stderr) > 1200 else stderr
        super().__init__(
            f"FFmpeg render process failed with exit code {returncode}.\n"
            f"Command: {' '.join(cmd)}\n"
            f"Error details:\n{snippet}"
        )


class FFmpegRenderWarning(BaseModel):
    """Structured notification for EditPlan features not executed by the FFmpeg renderer."""
    model_config = ConfigDict(frozen=True)

    code: str = Field(description="Machine-readable warning code (e.g. MULTITRACK_OVERLAY_UNSUPPORTED)")
    message: str = Field(description="Detailed explanation of the omitted or approximated feature")
    details: Dict[str, Any] = Field(default_factory=dict)


class FFmpegRenderPlan(BaseModel):
    """
    Explicit, inspectable rendering plan describing the FFmpeg execution before launch.
    """
    model_config = ConfigDict(frozen=True)

    plan_id: str
    output_path: Path
    command_args: List[str]
    filtergraph: str
    input_files: List[Path]
    clip_count: int
    duration_seconds: float
    target_width: int
    target_height: int
    target_fps: float
    has_audio: bool
    warnings: List[FFmpegRenderWarning] = Field(default_factory=list)


class FFmpegRenderResult(BaseModel):
    """
    Result of a completed FFmpeg rendering operation.
    """
    model_config = ConfigDict(frozen=True)

    output_path: Path
    duration_seconds: float
    file_size_bytes: int
    render_time_seconds: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: Optional[str]
    warnings: List[FFmpegRenderWarning] = Field(default_factory=list)


def _load_studio_config(config_path: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """Load default encoding parameters from config/studio_config.json if available."""
    default_config = {
        "video_codec": "libx264",
        "video_profile": "high",
        "pixel_format": "yuv420p",
        "crf": 20,
        "audio_codec": "aac",
        "audio_bitrate_kbps": 192,
        "audio_sample_rate_hz": 48000,
        "cpu_threads": 8,
        "cpu_preset": "medium",
    }

    path = Path(config_path) if config_path else Path("config/studio_config.json")
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            v_defaults = data.get("video_defaults", {})
            hw_defaults = data.get("hardware_acceleration", {})
            return {
                "video_codec": v_defaults.get("video_codec", default_config["video_codec"]),
                "video_profile": v_defaults.get("video_profile", default_config["video_profile"]),
                "pixel_format": v_defaults.get("pixel_format", default_config["pixel_format"]),
                "crf": v_defaults.get("crf", default_config["crf"]),
                "audio_codec": v_defaults.get("audio_codec", default_config["audio_codec"]),
                "audio_bitrate_kbps": v_defaults.get("audio_bitrate_kbps", default_config["audio_bitrate_kbps"]),
                "audio_sample_rate_hz": v_defaults.get("audio_sample_rate_hz", default_config["audio_sample_rate_hz"]),
                "cpu_threads": hw_defaults.get("cpu_threads", default_config["cpu_threads"]),
                "cpu_preset": hw_defaults.get("cpu_preset", default_config["cpu_preset"]),
            }
        except Exception:
            return default_config
    return default_config


class FFmpegBuilder:
    """
    Builds and executes an explicit FFmpeg render plan from a canonical EditPlan.
    """

    def __init__(
        self,
        plan: EditPlan,
        studio_config_path: Optional[Union[str, Path]] = None,
        ffmpeg_bin: Optional[str] = None,
        subtitle_file: Optional[Union[str, Path]] = None,
        fonts_dir: Optional[Union[str, Path]] = None,
        enable_continuous_zoom: bool = False,
        motion_curves: Optional[List[MotionCurve]] = None,
    ):
        self.plan = plan.with_deterministic_order()
        self.config = _load_studio_config(studio_config_path)
        self.ffmpeg_bin = ffmpeg_bin or get_ffmpeg_executable()
        self.subtitle_file = Path(subtitle_file).resolve() if subtitle_file else None
        self.fonts_dir = Path(fonts_dir).resolve() if fonts_dir else None
        self.enable_continuous_zoom = enable_continuous_zoom
        self.motion_curves = motion_curves
        self._warnings: List[FFmpegRenderWarning] = []

    def validate_preflight(self, strict: bool = False) -> None:
        """
        Validate EditPlan integrity, confirming media files exist on disk,
        timing bounds are valid, and detecting unsupported features.
        """
        if not self.plan.clips:
            raise FFmpegExportError(
                "Cannot render an EditPlan with zero visual clips. At least one video clip is required."
            )

        if self.plan.settings.fps <= 0 or not math.isfinite(self.plan.settings.fps):
            raise FFmpegExportError(f"Invalid timeline FPS: {self.plan.settings.fps}")

        if (
            self.plan.settings.target_resolution.width <= 0
            or self.plan.settings.target_resolution.height <= 0
        ):
            raise FFmpegExportError(
                f"Invalid resolution: {self.plan.settings.target_resolution.width}x"
                f"{self.plan.settings.target_resolution.height}"
            )

        # 1. Media existence and timing boundaries
        for clip in self.plan.clips:
            if clip.media_id not in self.plan.media_references:
                raise FFmpegExportError(
                    f"Clip '{clip.id}' references unregistered media_id '{clip.media_id}'."
                )

            media_ref = self.plan.media_references[clip.media_id]
            resolved = Path(media_ref.file_path).resolve()

            if not resolved.exists() or not resolved.is_file():
                raise MissingMediaError(media_id=clip.media_id, file_path=resolved)

            # Probe media to ensure it is not corrupt and check durations
            try:
                meta = probe_media(resolved)
            except (MediaNotFoundError, CorruptMediaError) as exc:
                raise FFmpegExportError(f"Cannot probe source media '{resolved}': {exc}") from exc

            # Validate range bounds
            if clip.source_in < 0.0 or clip.source_out <= clip.source_in:
                raise InvalidTimeRangeError(
                    f"Clip '{clip.id}' specifies invalid range [{clip.source_in}s -> {clip.source_out}s]."
                )

            # Check if source_in exceeds media duration
            if clip.source_in >= meta.duration_seconds:
                raise InvalidTimeRangeError(
                    f"Clip '{clip.id}' source_in ({clip.source_in}s) exceeds media duration ({meta.duration_seconds}s)."
                )

            # If source_out exceeds media duration by more than 0.1s tolerance
            if clip.source_out > (meta.duration_seconds + 0.1):
                raise InvalidTimeRangeError(
                    f"Clip '{clip.id}' source_out ({clip.source_out}s) exceeds media duration ({meta.duration_seconds}s)."
                )

        # 2. Overlays existence and timing bounds
        for overlay in self.plan.overlays:
            resolved_ov = Path(overlay.source_path).resolve()
            if not resolved_ov.exists() or not resolved_ov.is_file():
                raise FFmpegExportError(
                    f"Preflight validation failed: overlay '{overlay.id}' source asset was not found on disk at: '{resolved_ov}'"
                )
            if overlay.timeline_start < 0.0 or overlay.duration <= 0.0:
                raise InvalidTimeRangeError(
                    f"Overlay '{overlay.id}' specifies invalid timing: start={overlay.timeline_start}s, duration={overlay.duration}s"
                )

        # 3. Strict unsupported features check
        if strict:
            warnings = self.collect_warnings()
            if warnings:
                first = warnings[0]
                raise UnsupportedFeatureError(feature_code=first.code, message=first.message)

    def collect_warnings(self) -> List[FFmpegRenderWarning]:
        """
        Inspect EditPlan features and collect warnings for elements not executed
        by this single-track sequential CPU exporter.
        """
        warnings: List[FFmpegRenderWarning] = []

        # 1. Multi-track visual overlays
        tracks = set(clip.track for clip in self.plan.clips)
        if len(tracks) > 1:
            primary_track = "V1" if "V1" in tracks else sorted(tracks)[0]
            other_clips = [c for c in self.plan.clips if c.track != primary_track]
            warnings.append(
                FFmpegRenderWarning(
                    code="MULTITRACK_OVERLAY_UNSUPPORTED",
                    message=(
                        f"EditPlan contains {len(other_clips)} clip(s) on secondary tracks {sorted(tracks - {primary_track})}. "
                        "Multi-track visual overlays are not composited in this initial single-track FFmpeg exporter; "
                        f"only clips on primary track '{primary_track}' will be rendered."
                    ),
                    details={"primary_track": primary_track, "ignored_tracks": list(tracks - {primary_track})},
                )
            )

        # 2. Overlapping clips on same track
        sorted_clips = sorted(self.plan.clips, key=lambda c: c.timeline_start)
        for i in range(1, len(sorted_clips)):
            prev_clip = sorted_clips[i - 1]
            curr_clip = sorted_clips[i]
            if curr_clip.track == prev_clip.track and curr_clip.timeline_start < prev_clip.timeline_end:
                warnings.append(
                    FFmpegRenderWarning(
                        code="OVERLAPPING_CLIPS_ON_SAME_TRACK",
                        message=(
                            f"Clips '{prev_clip.id}' and '{curr_clip.id}' overlap in time on track '{curr_clip.track}'. "
                            "In FFmpeg sequential concatenation, overlapping clips are rendered sequentially."
                        ),
                        details={"track": curr_clip.track, "first_id": prev_clip.id, "second_id": curr_clip.id},
                    )
                )

        # 3. Clip speed changes
        for clip in self.plan.clips:
            if abs(clip.speed - 1.0) > 0.001:
                warnings.append(
                    FFmpegRenderWarning(
                        code="CLIP_SPEED_UNSUPPORTED",
                        message=(
                            f"Clip '{clip.id}' specifies speed multiplier {clip.speed}x. "
                            "Speed ramping is not applied in this initial FFmpeg exporter."
                        ),
                        details={"clip_id": clip.id, "speed": clip.speed},
                    )
                )

        # 4. Captions
        if self.plan.captions and not (self.subtitle_file and self.subtitle_file.exists()):
            warnings.append(
                FFmpegRenderWarning(
                    code="CAPTIONS_BURNING_UNSUPPORTED",
                    message=(
                        f"EditPlan contains {len(self.plan.captions)} caption cue(s). Burn-in subtitle rendering "
                        "is not applied in this initial FFmpeg exporter. Subtitles should be rendered via the "
                        "Remotion overlay pipeline or passed via subtitle_file."
                    ),
                    details={"caption_count": len(self.plan.captions)},
                )
            )

        # 5. Audio fades & ducking
        for audio in self.plan.audio_tracks:
            if audio.track == "A1":
                if audio.fade and (audio.fade.fade_in_seconds > 0.0 or audio.fade.fade_out_seconds > 0.0):
                    warnings.append(
                        FFmpegRenderWarning(
                            code="AUDIO_FADE_UNSUPPORTED",
                            message=f"Audio track '{audio.id}' specifies fade transitions which are not applied.",
                            details={"audio_id": audio.id},
                        )
                    )
                if audio.ducking_envelope:
                    warnings.append(
                        FFmpegRenderWarning(
                            code="AUDIO_DUCKING_UNSUPPORTED",
                            message=f"Audio track '{audio.id}' specifies dynamic ducking which is not applied.",
                            details={"audio_id": audio.id},
                        )
                    )

        return warnings

    def build_filtergraph(self) -> Tuple[str, List[Path], List[ClipPlan], bool]:
        """
        Construct the deterministic FFmpeg filter_complex string and map of input files.

        Returns:
            Tuple of (filtergraph_str, input_files_list, active_clips_list, has_audio)
        """
        # Determine active clips (primary track or all non-overlapping clips)
        tracks = set(clip.track for clip in self.plan.clips)
        primary_track = "V1" if "V1" in tracks else sorted(tracks)[0]
        active_clips = [c for c in self.plan.clips if c.track == primary_track]
        active_clips = sorted(active_clips, key=lambda c: (c.timeline_start, c.id))

        # Collect unique input files deterministically
        unique_media_ids: List[str] = []
        for clip in active_clips:
            if clip.media_id not in unique_media_ids:
                unique_media_ids.append(clip.media_id)

        # Detect secondary audio tracks (e.g. background music)
        secondary_audio = [
            at for at in self.plan.audio_tracks
            if at.track != "A1" and at.media_id in self.plan.media_references
        ]
        for at in secondary_audio:
            if at.media_id not in unique_media_ids:
                unique_media_ids.append(at.media_id)

        input_files: List[Path] = [
            Path(self.plan.media_references[mid].file_path).resolve()
            for mid in unique_media_ids
        ]
        media_id_to_input_idx: Dict[str, int] = {
            mid: idx for idx, mid in enumerate(unique_media_ids)
        }

        # Track overlay input indices
        overlay_input_indices: Dict[str, int] = {}
        for overlay in self.plan.overlays:
            ov_path = Path(overlay.source_path).resolve()
            if ov_path not in input_files:
                input_files.append(ov_path)
            overlay_input_indices[overlay.id] = input_files.index(ov_path)

        # Determine if audio is present in any active clip
        has_audio = any(
            self.plan.media_references[c.media_id].has_audio for c in active_clips
        )

        settings = self.plan.settings
        target_w = settings.target_resolution.width
        target_h = settings.target_resolution.height
        target_fps = settings.fps
        sample_rate = self.config["audio_sample_rate_hz"]

        filter_segments: List[str] = []

        # Continuous zoom motion curves
        motion_map: Dict[str, MotionCurve] = {}
        if self.enable_continuous_zoom or self.motion_curves is not None:
            if self.motion_curves is not None:
                motion_map = {mc.clip_id: mc for mc in self.motion_curves}
            else:
                calculated_curves = calculate_continuous_zoom_plan(active_clips, target_fps=target_fps)
                motion_map = {mc.clip_id: mc for mc in calculated_curves}

        # Build clip trimming and scaling segments
        for k, clip in enumerate(active_clips):
            src_idx = media_id_to_input_idx[clip.media_id]
            media_ref = self.plan.media_references[clip.media_id]

            if clip.id in motion_map:
                curve = motion_map[clip.id]
                if curve.is_static:
                    # Static 100% scale
                    v_filter = (
                        f"[{src_idx}:v]trim=start={clip.source_in:.4f}:end={clip.source_out:.4f},"
                        f"setpts=PTS-STARTPTS,"
                        f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                        f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,"
                        f"setsar=1,"
                        f"fps={target_fps}[v{k}]"
                    )
                else:
                    # Subpixel bicubic scaling with exact centered crop (eliminates zoompan integer coordinate jitter)
                    subpixel_filter = curve.to_ffmpeg_subpixel_scale_filter(width=target_w, height=target_h)
                    v_filter = (
                        f"[{src_idx}:v]trim=start={clip.source_in:.4f}:end={clip.source_out:.4f},"
                        f"setpts=PTS-STARTPTS,"
                        f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                        f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,"
                        f"setsar=1,"
                        f"fps={target_fps},"
                        f"{subpixel_filter}[v{k}]"
                    )
            else:
                # Inspect punch-in zoom from tags
                zoom_ratio = 1.0
                for tag in clip.tags:
                    if tag.startswith("punch_in:") or tag.startswith("zoom:"):
                        try:
                            zoom_ratio = float(tag.split(":")[1])
                        except ValueError:
                            pass

                if abs(zoom_ratio - 1.0) > 0.01:
                    crop_step = (
                        f"crop=in_w/{zoom_ratio:.4f}:in_h/{zoom_ratio:.4f}:"
                        f"(in_w-in_w/{zoom_ratio:.4f})/2:(in_h-in_h/{zoom_ratio:.4f})/2,"
                    )
                else:
                    crop_step = ""

                # Video filter
                # 1. trim source interval
                # 2. reset PTS
                # 3. optional punch-in crop
                # 4. scale preserving aspect ratio inside canvas (decrease)
                # 5. pad to target resolution (letterbox / pillarbox)
                # 6. setsar=1
                # 7. fps=target_fps
                v_filter = (
                    f"[{src_idx}:v]trim=start={clip.source_in:.4f}:end={clip.source_out:.4f},"
                    f"setpts=PTS-STARTPTS,"
                    f"{crop_step}"
                    f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                    f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,"
                    f"setsar=1,"
                    f"fps={target_fps}[v{k}]"
                )
            filter_segments.append(v_filter)

            # Audio filter
            if has_audio:
                if media_ref.has_audio:
                    a_filter = (
                        f"[{src_idx}:a]atrim=start={clip.source_in:.4f}:end={clip.source_out:.4f},"
                        f"asetpts=PTS-STARTPTS,"
                        f"aformat=sample_rates={sample_rate}:channel_layouts=stereo[a{k}]"
                    )
                else:
                    # Generate silent pad of matching duration
                    clip_dur = clip.source_out - clip.source_in
                    a_filter = (
                        f"anullsrc=r={sample_rate}:cl=stereo,"
                        f"atrim=duration={clip_dur:.4f},"
                        f"asetpts=PTS-STARTPTS[a{k}]"
                    )
                filter_segments.append(a_filter)

        # Build concat filter
        concat_inputs = ""
        for k in range(len(active_clips)):
            concat_inputs += f"[v{k}]"
            if has_audio:
                concat_inputs += f"[a{k}]"

        n_clips = len(active_clips)
        has_overlays = bool(self.plan.overlays)
        has_subtitles = bool(self.subtitle_file and self.subtitle_file.exists())

        if has_overlays:
            v_out_label = "[v_concat]"
        elif has_subtitles:
            v_out_label = "[pre_sub_v]"
        else:
            v_out_label = "[outv]"

        if secondary_audio and has_audio:
            # Route dialogue concat to intermediate label [dialogue_bus]
            concat_filter = f"{concat_inputs}concat=n={n_clips}:v=1:a=1{v_out_label}[dialogue_bus]"
            filter_segments.append(concat_filter)

            cur_mix_bus = "dialogue_bus"
            for s_idx, at in enumerate(secondary_audio):
                s_src_idx = media_id_to_input_idx[at.media_id]
                gain_linear = 10.0 ** (at.gain_db / 20.0)
                fades = ""
                if at.fade:
                    if at.fade.fade_in_seconds > 0.0:
                        fades += f",afade=t=in:ss=0:d={at.fade.fade_in_seconds:.2f}"
                    if at.fade.fade_out_seconds > 0.0 and at.duration > at.fade.fade_out_seconds:
                        fades += f",afade=t=out:st={(at.duration - at.fade.fade_out_seconds):.2f}:d={at.fade.fade_out_seconds:.2f}"

                music_chain = (
                    f"[{s_src_idx}:a]atrim=start={at.source_in:.4f}:end={at.source_out:.4f},"
                    f"asetpts=PTS-STARTPTS,"
                    f"volume={gain_linear:.4f}{fades},"
                    f"aformat=sample_rates={sample_rate}:channel_layouts=stereo[sec_a{s_idx}]"
                )
                filter_segments.append(music_chain)

                if at.ducking_envelope:
                    split_mix = f"{cur_mix_bus}_mix"
                    split_sc = f"{cur_mix_bus}_sc"
                    filter_segments.append(f"[{cur_mix_bus}]asplit=2[{split_mix}][{split_sc}]")
                    duck_filter = (
                        f"[sec_a{s_idx}][{split_sc}]sidechaincompress=threshold=0.08:ratio=4:attack=50:release=300[sec_a{s_idx}_ducked]"
                    )
                    filter_segments.append(duck_filter)
                    music_feed = f"[sec_a{s_idx}_ducked]"
                    voice_feed = f"[{split_mix}]"
                else:
                    music_feed = f"[sec_a{s_idx}]"
                    voice_feed = f"[{cur_mix_bus}]"

                next_mix_bus = "outa" if s_idx == len(secondary_audio) - 1 else f"mix_bus_{s_idx}"
                mix_filter = (
                    f"{voice_feed}{music_feed}amix=inputs=2:duration=first:dropout_transition=2:normalize=0[{next_mix_bus}]"
                )
                filter_segments.append(mix_filter)
                cur_mix_bus = next_mix_bus
        else:
            if has_audio:
                concat_filter = f"{concat_inputs}concat=n={n_clips}:v=1:a=1{v_out_label}[outa]"
            else:
                concat_filter = f"{concat_inputs}concat=n={n_clips}:v=1:a=0{v_out_label}"
            filter_segments.append(concat_filter)

        # Overlays compositing chain
        cur_v_bus = "v_concat"
        if has_overlays:
            sorted_overlays = sorted(self.plan.overlays, key=lambda o: (o.timeline_start, o.layer, o.id))
            for j, ov in enumerate(sorted_overlays):
                is_last_overlay = (j == len(sorted_overlays) - 1)
                next_v_bus = "[pre_sub_v]" if (is_last_overlay and has_subtitles) else ("[outv]" if is_last_overlay else f"[v_comp{j}]")
                ov_src_idx = overlay_input_indices[ov.id]

                fade_d = ov.transition.duration_seconds if ov.transition else 0.30
                if fade_d > 0.0:
                    effective_fade = min(fade_d, ov.duration / 2.0)
                    st = ov.timeline_start
                    end_t = ov.timeline_end
                    fades = f",fade=t=in:st={st:.4f}:d={effective_fade:.4f}:alpha=1,fade=t=out:st={(end_t - effective_fade):.4f}:d={effective_fade:.4f}:alpha=1"
                else:
                    fades = ""

                scale_filter = ""
                if ov.position.width or ov.position.height:
                    w_str = str(ov.position.width) if ov.position.width else "-1"
                    h_str = str(ov.position.height) if ov.position.height else "-1"
                    scale_filter = f"scale={w_str}:{h_str},"

                loop_frames = max(1, int(math.ceil(ov.timeline_end * target_fps)))
                ov_source_chain = (
                    f"[{ov_src_idx}:v]loop=loop={loop_frames}:size=1:start=0,"
                    f"{scale_filter}"
                    f"format=rgba{fades}[ov_{j}]"
                )
                filter_segments.append(ov_source_chain)

                comp_step = (
                    f"[{cur_v_bus}][ov_{j}]overlay=x={ov.position.x}:y={ov.position.y}:"
                    f"eof_action=pass:enable='between(t,{ov.timeline_start:.4f},{ov.timeline_end:.4f})'{next_v_bus}"
                )
                filter_segments.append(comp_step)
                cur_v_bus = f"v_comp{j}"

        if has_subtitles:
            try:
                sub_rel = self.subtitle_file.relative_to(Path.cwd()).as_posix()
            except ValueError:
                sub_rel = self.subtitle_file.as_posix()
            sub_filter = f"subtitles={sub_rel}"
            if self.fonts_dir and self.fonts_dir.exists():
                try:
                    fonts_rel = self.fonts_dir.relative_to(Path.cwd()).as_posix()
                except ValueError:
                    fonts_rel = self.fonts_dir.as_posix()
                sub_filter += f":fontsdir={fonts_rel}"
            filter_segments.append(f"[pre_sub_v]{sub_filter}[outv]")

        filtergraph = ";".join(filter_segments)

        return (filtergraph, input_files, active_clips, has_audio)

    def plan_render(
        self,
        output_path: Union[str, Path],
        overwrite: bool = False,
        strict: bool = False,
    ) -> FFmpegRenderPlan:
        """
        Assemble the complete command arguments, filtergraph, and parameters without executing.
        """
        out_file = Path(output_path).resolve()

        if out_file.exists() and not overwrite:
            raise RenderOutputExistsError(output_path=out_file)

        self.validate_preflight(strict=strict)
        self._warnings = self.collect_warnings()

        filtergraph, input_files, active_clips, has_audio = self.build_filtergraph()

        # Build command list
        cmd: List[str] = [self.ffmpeg_bin]

        # Overwrite flag: -y (overwrite) or -n (never overwrite)
        cmd.append("-y" if overwrite else "-n")

        # Inputs
        for inp in input_files:
            cmd.extend(["-i", str(inp)])

        # Complex filter
        cmd.extend(["-filter_complex", filtergraph])

        # Maps
        cmd.extend(["-map", "[outv]"])
        if has_audio:
            cmd.extend(["-map", "[outa]"])

        # Video encoding parameters
        cmd.extend([
            "-c:v", self.config["video_codec"],
            "-preset", self.config["cpu_preset"],
            "-crf", str(self.config["crf"]),
            "-pix_fmt", self.config["pixel_format"],
            "-threads", str(self.config["cpu_threads"]),
        ])

        # Audio encoding parameters
        if has_audio:
            cmd.extend([
                "-c:a", self.config["audio_codec"],
                "-b:a", f"{self.config['audio_bitrate_kbps']}k",
                "-ar", str(self.config["audio_sample_rate_hz"]),
            ])

        # Container flags
        cmd.extend(["-movflags", "+faststart"])

        # Output
        cmd.append(str(out_file))

        total_duration = sum(c.duration for c in active_clips)

        return FFmpegRenderPlan(
            plan_id=self.plan.plan_id,
            output_path=out_file,
            command_args=cmd,
            filtergraph=filtergraph,
            input_files=input_files,
            clip_count=len(active_clips),
            duration_seconds=round(total_duration, 4),
            target_width=self.plan.settings.target_resolution.width,
            target_height=self.plan.settings.target_resolution.height,
            target_fps=self.plan.settings.fps,
            has_audio=has_audio,
            warnings=list(self._warnings),
        )

    def render(
        self,
        output_path: Union[str, Path],
        overwrite: bool = False,
        strict: bool = False,
    ) -> FFmpegRenderResult:
        """
        Execute the FFmpeg rendering plan and return verified FFmpegRenderResult.
        """
        plan = self.plan_render(output_path=output_path, overwrite=overwrite, strict=strict)
        plan.output_path.parent.mkdir(parents=True, exist_ok=True)

        t_start = time.perf_counter()

        proc = subprocess.run(
            plan.command_args,
            capture_output=True,
            text=True,
        )

        render_time = time.perf_counter() - t_start

        if proc.returncode != 0:
            raise RenderExecutionError(
                returncode=proc.returncode,
                cmd=plan.command_args,
                stderr=proc.stderr,
            )

        if not plan.output_path.exists():
            raise FFmpegExportError(f"Render completed but output file '{plan.output_path}' was not found.")

        # Probe output media to verify stream metadata and duration
        meta = probe_media(plan.output_path)

        audio_codec = meta.audio_streams[0].codec_name if meta.audio_streams else None

        return FFmpegRenderResult(
            output_path=plan.output_path,
            duration_seconds=meta.duration_seconds,
            file_size_bytes=meta.file_size_bytes,
            render_time_seconds=round(render_time, 4),
            width=meta.video_streams[0].width if meta.video_streams else 0,
            height=meta.video_streams[0].height if meta.video_streams else 0,
            fps=meta.video_streams[0].fps if meta.video_streams and meta.video_streams[0].fps else plan.target_fps,
            video_codec=meta.video_streams[0].codec_name if meta.video_streams else "unknown",
            audio_codec=audio_codec,
            warnings=list(self._warnings),
        )


def plan_ffmpeg_render(
    plan: EditPlan,
    output_path: Union[str, Path],
    overwrite: bool = False,
    strict: bool = False,
    studio_config_path: Optional[Union[str, Path]] = None,
    subtitle_file: Optional[Union[str, Path]] = None,
    fonts_dir: Optional[Union[str, Path]] = None,
    enable_continuous_zoom: bool = False,
    motion_curves: Optional[List[MotionCurve]] = None,
) -> FFmpegRenderPlan:
    """
    Convenience function: assemble an FFmpegRenderPlan without executing FFmpeg.
    """
    builder = FFmpegBuilder(
        plan=plan,
        studio_config_path=studio_config_path,
        subtitle_file=subtitle_file,
        fonts_dir=fonts_dir,
        enable_continuous_zoom=enable_continuous_zoom,
        motion_curves=motion_curves,
    )
    return builder.plan_render(output_path=output_path, overwrite=overwrite, strict=strict)


def render_ffmpeg_mp4(
    plan: EditPlan,
    output_path: Union[str, Path],
    overwrite: bool = False,
    strict: bool = False,
    studio_config_path: Optional[Union[str, Path]] = None,
    subtitle_file: Optional[Union[str, Path]] = None,
    fonts_dir: Optional[Union[str, Path]] = None,
    enable_continuous_zoom: bool = False,
    motion_curves: Optional[List[MotionCurve]] = None,
) -> FFmpegRenderResult:
    """
    Convenience function: assemble and execute an FFmpeg render operation to produce an MP4 file.
    """
    builder = FFmpegBuilder(
        plan=plan,
        studio_config_path=studio_config_path,
        subtitle_file=subtitle_file,
        fonts_dir=fonts_dir,
        enable_continuous_zoom=enable_continuous_zoom,
        motion_curves=motion_curves,
    )
    return builder.render(output_path=output_path, overwrite=overwrite, strict=strict)
