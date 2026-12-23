"""
core.style_engine.analyzer — Deterministic Reference Video Style Analysis Engine

Inspects user-supplied reference videos and extracts:
- Container, stream, and physical dimensions (resolution, aspect ratio, fps, duration).
- Cut frequency, shot lengths, and Average Shot Length (ASL).
- Visual framing indicators, luminance, contrast, and basic motion statistics.
- Audio loudness, dynamic range, and activity profiles.
- Inferred style traits strictly backed by mathematical evidence and confidence scores.
- Chronological timestamped observations and explicit system limitations.
"""

import json
import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

from core.analyzer.models import MediaMetadata
from core.analyzer.probing import (
    CorruptMediaError,
    MediaNotFoundError,
    probe_media,
)
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.analyzer.scene_detector import detect_scenes
from core.style_engine.models import (
    AudioMetrics,
    FramingVisualMetrics,
    InferredStyleTrait,
    PacingMetrics,
    ReferenceMediaInfo,
    ReferenceStyleReport,
    TimestampedObservation,
)


class ReferenceAnalysisError(Exception):
    """Base exception for reference video analysis failures."""
    pass


class ReferenceVideoAnalyzer:
    """
    Deterministic analyzer for inspecting reference videos and extracting
    objective editorial and visual characteristics into structured style reports.
    """

    def __init__(
        self,
        default_scene_threshold: float = 27.0,
        max_visual_samples: int = 60,
    ) -> None:
        """
        Initialize the reference video analyzer.

        Args:
            default_scene_threshold: ContentDetector sensitivity for scene detection.
            max_visual_samples: Maximum number of frames to sample for visual/motion analysis.
        """
        self.default_scene_threshold = default_scene_threshold
        self.max_visual_samples = max_visual_samples

    def analyze(
        self,
        video_path: Union[str, Path],
        job_dir: Optional[Union[str, Path]] = None,
        output_path: Optional[Union[str, Path]] = None,
        output_filename: Optional[str] = None,
        keyframes_subfolder: Optional[str] = None,
        scene_threshold: Optional[float] = None,
        extract_keyframe_images: bool = False,
    ) -> ReferenceStyleReport:
        """
        Perform complete, deterministic style analysis on a reference video.

        Args:
            video_path: Path to the reference video file (must exist and be readable).
            job_dir: Optional job directory under which report and diagnostic artifacts are saved.
            output_path: Optional explicit output path for the JSON style report.
            output_filename: Optional explicit filename under job_dir/style_reports/.
            keyframes_subfolder: Optional subfolder name under job_dir/style_reports/ for keyframes.
            scene_threshold: Optional sensitivity override for scene cut detection.
            extract_keyframe_images: When True and job_dir is provided, saves cut thumbnail images.

        Returns:
            A validated ReferenceStyleReport instance.

        Raises:
            MediaNotFoundError: If video_path does not exist.
            CorruptMediaError: If the media container or video streams are corrupt/unreadable.
            ReferenceAnalysisError: If a fatal inspection failure occurs.
        """
        resolved_path = Path(video_path).resolve()
        if not resolved_path.is_file():
            raise MediaNotFoundError(f"Reference video file not found: {resolved_path}")

        # 1. Probe media streams and physical properties
        metadata = probe_media(resolved_path)
        if not metadata.has_video or not metadata.primary_video:
            raise CorruptMediaError(f"Reference media contains no valid video stream: {resolved_path}")

        primary_video = metadata.primary_video
        primary_audio = metadata.primary_audio
        duration = float(metadata.duration_seconds or primary_video.duration_seconds or 0.0)

        media_info = ReferenceMediaInfo(
            file_path=resolved_path,
            file_name=resolved_path.name,
            file_size_bytes=metadata.file_size_bytes,
            duration_seconds=duration,
            width=primary_video.width,
            height=primary_video.height,
            aspect_ratio=primary_video.aspect_ratio or f"{primary_video.width}:{primary_video.height}",
            fps=float(primary_video.fps),
            frame_rate_rational=primary_video.frame_rate_rational,
            container_format=metadata.container_format,
            video_codec=primary_video.codec_name,
            has_audio=metadata.has_audio,
            audio_codec=primary_audio.codec_name if primary_audio else None,
            audio_sample_rate=primary_audio.sample_rate if primary_audio else None,
            audio_channels=primary_audio.channels if primary_audio else None,
        )

        warnings: List[str] = []
        observations: List[TimestampedObservation] = []

        # 2. Extract pacing and scene cut metrics
        threshold = scene_threshold if scene_threshold is not None else self.default_scene_threshold
        pacing_metrics, pacing_obs, pacing_warns = self._analyze_pacing(resolved_path, duration, threshold)
        observations.extend(pacing_obs)
        warnings.extend(pacing_warns)

        # 3. Extract visual framing and motion metrics via OpenCV
        visual_metrics, visual_obs, visual_warns = self._analyze_visuals(
            resolved_path,
            primary_video.width,
            primary_video.height,
            primary_video.fps,
            duration,
        )
        observations.extend(visual_obs)
        warnings.extend(visual_warns)

        # 4. Extract audio loudness and dynamics via FFmpeg
        audio_metrics, audio_obs, audio_warns = self._analyze_audio(resolved_path, metadata)
        observations.extend(audio_obs)
        warnings.extend(audio_warns)

        # 5. Infer editorial style traits based on objective measurements
        inferred_traits = self._infer_style_traits(media_info, pacing_metrics, visual_metrics, audio_metrics)

        # 6. Sort observations chronologically
        observations.sort(key=lambda o: (o.timestamp_seconds, o.event_type))

        # 7. Define explicit scope limitations
        limitations = [
            "Objective metrics (resolution, fps, cut timestamps, loudness) are mathematically extracted from stream bitstreams.",
            "Visual motion metrics are estimated from downscaled luminance differences across sampled frames; optical flow vector tracking is deferred.",
            "Audio analysis evaluates physical loudness and dynamic variation; semantic vocal vs. background music separation is deferred.",
            "Style replication is advisory and heuristic; no copyrighted assets, protected audio, or third-party logos are copied.",
            "Caption and typography analysis is strictly deferred in Phase 4.3A; future caption work will consult the user's caption-guidelines PDF.",
        ]

        report = ReferenceStyleReport(
            schema_version="1.0.0",
            analyzed_at=datetime.now(timezone.utc).isoformat(),
            media_info=media_info,
            pacing=pacing_metrics,
            visual_and_framing=visual_metrics,
            audio=audio_metrics,
            inferred_traits=inferred_traits,
            timestamped_observations=observations,
            limitations=limitations,
            warnings=warnings,
        )

        # 8. Save diagnostic keyframes if requested and job_dir provided
        if extract_keyframe_images and job_dir:
            if keyframes_subfolder:
                keyframe_dir = Path(job_dir) / "style_reports" / keyframes_subfolder
            else:
                keyframe_dir = Path(job_dir) / "style_reports" / "diagnostic_keyframes"
            self._save_diagnostic_keyframes(resolved_path, pacing_metrics.scene_cut_timestamps, keyframe_dir)

        # 9. Persist report to disk if job_dir or output_path specified
        target_file = None
        if output_path:
            target_file = Path(output_path).resolve()
        elif job_dir:
            if output_filename:
                target_file = (Path(job_dir) / "style_reports" / output_filename).resolve()
            else:
                target_file = (Path(job_dir) / "style_reports" / "reference_style_report.json").resolve()

        if target_file:
            self._write_report(report, target_file)

        return report

    def _analyze_pacing(
        self,
        video_path: Path,
        duration: float,
        threshold: float,
    ) -> Tuple[PacingMetrics, List[TimestampedObservation], List[str]]:
        """Extract cut boundaries and calculate shot statistics."""
        warnings: List[str] = []
        observations: List[TimestampedObservation] = []

        cut_timestamps: List[float] = []
        try:
            cut_timestamps = detect_scenes(video_path, threshold=threshold)
        except Exception as exc:
            warnings.append(f"Visual scene detection failed or was skipped: {exc}")
            cut_timestamps = []

        # Derive shot durations from cut points and video duration
        shot_boundaries = [0.0] + [c for c in cut_timestamps if 0.0 < c < duration] + ([duration] if duration > 0.0 else [])
        shot_lengths: List[float] = []
        for i in range(len(shot_boundaries) - 1):
            shot_len = round(shot_boundaries[i + 1] - shot_boundaries[i], 4)
            if shot_len > 0.0:
                shot_lengths.append(shot_len)

        if not shot_lengths:
            shot_lengths = [round(duration, 4)] if duration > 0.0 else [0.0]

        shot_count = len(shot_lengths)
        avg_shot_length = float(np.mean(shot_lengths)) if shot_lengths else 0.0
        median_shot_length = float(np.median(shot_lengths)) if shot_lengths else 0.0
        min_shot_length = float(np.min(shot_lengths)) if shot_lengths else 0.0
        max_shot_length = float(np.max(shot_lengths)) if shot_lengths else 0.0
        std_shot_length = float(np.std(shot_lengths)) if shot_lengths else 0.0

        cut_count = len(cut_timestamps)
        duration_minutes = duration / 60.0 if duration > 0.0 else 0.0
        cut_frequency_cpm = round(cut_count / duration_minutes, 2) if duration_minutes > 0.0 else 0.0
        cut_frequency_cps = round(cut_count / duration, 4) if duration > 0.0 else 0.0

        # Build timestamped observations for each cut
        for idx, cut in enumerate(cut_timestamps):
            prev_len = shot_lengths[idx] if idx < len(shot_lengths) else 0.0
            observations.append(
                TimestampedObservation(
                    timestamp_seconds=cut,
                    event_type="scene_cut",
                    description=f"Scene cut detected at {cut:.3f}s (Shot {idx + 2} starts; previous shot duration: {prev_len:.2f}s)",
                    confidence=0.90,
                )
            )

        metrics = PacingMetrics(
            shot_count=shot_count,
            scene_cut_timestamps=[round(c, 4) for c in cut_timestamps],
            shot_lengths=shot_lengths,
            avg_shot_length_seconds=round(avg_shot_length, 3),
            median_shot_length_seconds=round(median_shot_length, 3),
            min_shot_length_seconds=round(min_shot_length, 3),
            max_shot_length_seconds=round(max_shot_length, 3),
            std_shot_length_seconds=round(std_shot_length, 3),
            cut_frequency_cpm=cut_frequency_cpm,
            cut_frequency_cps=cut_frequency_cps,
        )

        return metrics, observations, warnings

    def _analyze_visuals(
        self,
        video_path: Path,
        width: int,
        height: int,
        fps: float,
        duration: float,
    ) -> Tuple[FramingVisualMetrics, List[TimestampedObservation], List[str]]:
        """Sample video frames to compute luminance, contrast, and inter-frame differences."""
        warnings: List[str] = []
        observations: List[TimestampedObservation] = []

        # Determine framing and resolution class
        if height > width:
            orientation = "portrait"
            if width == 1080 and height == 1920:
                res_class = "Vertical Full HD (1080x1920, 9:16)"
            elif width == 720 and height == 1280:
                res_class = "Vertical HD (720x1280, 9:16)"
            else:
                res_class = f"Vertical Custom ({width}x{height})"
        elif width > height:
            orientation = "landscape"
            if width == 1920 and height == 1080:
                res_class = "Landscape Full HD (1920x1080, 16:9)"
            elif width == 3840 and height == 2160:
                res_class = "Landscape 4K UHD (3840x2160, 16:9)"
            else:
                res_class = f"Landscape Custom ({width}x{height})"
        else:
            orientation = "square"
            res_class = f"Square ({width}x{height}, 1:1)"

        observations.append(
            TimestampedObservation(
                timestamp_seconds=0.0,
                event_type="framing_note",
                description=f"Aspect ratio classified as {orientation} ({res_class})",
                confidence=1.0,
            )
        )

        # Sample frames across video duration
        sample_count = min(self.max_visual_samples, max(5, int(duration))) if duration > 0 else 0
        if sample_count <= 0:
            metrics = FramingVisualMetrics(
                orientation=orientation,
                resolution_class=res_class,
                sampled_frames_count=0,
                mean_brightness=0.0,
                mean_contrast=0.0,
                mean_inter_frame_difference_pct=0.0,
                max_inter_frame_difference_pct=0.0,
                high_motion_frame_ratio=0.0,
            )
            return metrics, observations, warnings

        sample_interval = duration / sample_count
        brightness_list: List[float] = []
        contrast_list: List[float] = []
        diff_list: List[float] = []
        prev_small_gray: Optional[np.ndarray] = None

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            warnings.append(f"OpenCV could not open video stream for visual sampling: {video_path}")
            cap.release()
            metrics = FramingVisualMetrics(
                orientation=orientation,
                resolution_class=res_class,
                sampled_frames_count=0,
                mean_brightness=0.0,
                mean_contrast=0.0,
                mean_inter_frame_difference_pct=0.0,
                max_inter_frame_difference_pct=0.0,
                high_motion_frame_ratio=0.0,
            )
            return metrics, observations, warnings

        try:
            for s_idx in range(sample_count):
                sample_time = s_idx * sample_interval
                target_frame = int(sample_time * fps)
                cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
                ret, frame = cap.read()
                if not ret or frame is None:
                    continue

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                brightness_list.append(float(np.mean(gray)))
                contrast_list.append(float(np.std(gray)))

                # Downsample to thumbnail for robust, fast diff computation
                small_gray = cv2.resize(gray, (160, 90))
                if prev_small_gray is not None:
                    diff_val = float(np.mean(np.abs(small_gray.astype(float) - prev_small_gray.astype(float))) / 255.0 * 100.0)
                    diff_list.append(diff_val)

                    if diff_val >= 20.0:
                        observations.append(
                            TimestampedObservation(
                                timestamp_seconds=round(sample_time, 2),
                                event_type="visual_spike",
                                description=f"Significant visual change detected (delta: {diff_val:.1f}%)",
                                confidence=0.85,
                            )
                        )

                prev_small_gray = small_gray
        except Exception as exc:
            warnings.append(f"Error during visual sampling: {exc}")
        finally:
            cap.release()

        mean_brightness = float(np.mean(brightness_list)) if brightness_list else 0.0
        mean_contrast = float(np.mean(contrast_list)) if contrast_list else 0.0
        mean_diff = float(np.mean(diff_list)) if diff_list else 0.0
        max_diff = float(np.max(diff_list)) if diff_list else 0.0
        high_motion_count = sum(1 for d in diff_list if d >= 12.0)
        high_motion_ratio = high_motion_count / len(diff_list) if diff_list else 0.0

        metrics = FramingVisualMetrics(
            orientation=orientation,
            resolution_class=res_class,
            sampled_frames_count=len(brightness_list),
            mean_brightness=round(mean_brightness, 2),
            mean_contrast=round(mean_contrast, 2),
            mean_inter_frame_difference_pct=round(mean_diff, 2),
            max_inter_frame_difference_pct=round(max_diff, 2),
            high_motion_frame_ratio=round(high_motion_ratio, 3),
        )

        return metrics, observations, warnings

    def _analyze_audio(
        self,
        video_path: Path,
        metadata: MediaMetadata,
    ) -> Tuple[AudioMetrics, List[TimestampedObservation], List[str]]:
        """Inspect audio loudness, peak levels, and dynamic variation via FFmpeg."""
        warnings: List[str] = []
        observations: List[TimestampedObservation] = []

        if not metadata.has_audio:
            audio_metrics = AudioMetrics(
                has_audio=False,
                mean_volume_db=None,
                max_volume_db=None,
                integrated_loudness_lufs=None,
                loudness_range_lu=None,
                dynamic_range_db=None,
                speech_music_presence="no_audio",
                audio_summary="No audio stream detected in reference media.",
            )
            observations.append(
                TimestampedObservation(
                    timestamp_seconds=0.0,
                    event_type="audio_note",
                    description="Reference media contains no audio stream.",
                    confidence=1.0,
                )
            )
            return audio_metrics, observations, warnings

        # Run volumedetect and ebur128 filters via FFmpeg
        mean_vol: Optional[float] = None
        max_vol: Optional[float] = None
        integrated_lufs: Optional[float] = None
        loudness_range: Optional[float] = None

        try:
            ffmpeg_exe = get_ffmpeg_executable()
            # 1. volumedetect
            cmd_vol = [ffmpeg_exe, "-hide_banner", "-i", str(video_path), "-vn", "-af", "volumedetect", "-f", "null", "-"]
            proc_vol = subprocess.run(cmd_vol, capture_output=True, text=True, timeout=30)
            for line in proc_vol.stderr.splitlines():
                mean_match = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", line)
                if mean_match:
                    mean_vol = float(mean_match.group(1))
                max_match = re.search(r"max_volume:\s*([-\d.]+)\s*dB", line)
                if max_match:
                    max_vol = float(max_match.group(1))

            # 2. ebur128
            cmd_ebu = [ffmpeg_exe, "-hide_banner", "-i", str(video_path), "-vn", "-af", "ebur128", "-f", "null", "-"]
            proc_ebu = subprocess.run(cmd_ebu, capture_output=True, text=True, timeout=30)
            in_summary = False
            for line in proc_ebu.stderr.splitlines():
                if "Summary:" in line:
                    in_summary = True
                if in_summary:
                    lufs_match = re.search(r"I:\s*([-\d.]+)\s*LUFS", line)
                    if lufs_match:
                        integrated_lufs = float(lufs_match.group(1))
                    lra_match = re.search(r"LRA:\s*([-\d.]+)\s*LU", line)
                    if lra_match:
                        loudness_range = float(lra_match.group(1))

        except Exception as exc:
            warnings.append(f"FFmpeg audio loudness analysis encountered an issue: {exc}")

        dynamic_range: Optional[float] = None
        if mean_vol is not None and max_vol is not None:
            dynamic_range = round(max_vol - mean_vol, 2)

        # Characterize audio profile based on loudness variation
        if max_vol is not None and max_vol < -50.0:
            presence = "audio_silent_or_low"
            summary_desc = "Audio stream is nearly silent (peak < -50 dBFS)."
        elif dynamic_range is not None and dynamic_range >= 14.0:
            presence = "audio_present_dynamic"
            summary_desc = f"Dynamic audio activity detected (peak: {max_vol} dBFS, dynamic range: {dynamic_range} dB)."
        else:
            presence = "audio_present_consistent"
            summary_desc = f"Consistent/compressed audio bed detected (peak: {max_vol} dBFS, dynamic range: {dynamic_range} dB)."

        if integrated_lufs is not None:
            summary_desc += f" Integrated loudness: {integrated_lufs} LUFS (LRA: {loudness_range} LU)."

        summary_desc += " Note: Deep semantic stem separation (dialogue vs. music) is deferred."

        audio_metrics = AudioMetrics(
            has_audio=True,
            mean_volume_db=mean_vol,
            max_volume_db=max_vol,
            integrated_loudness_lufs=integrated_lufs,
            loudness_range_lu=loudness_range,
            dynamic_range_db=dynamic_range,
            speech_music_presence=presence,
            audio_summary=summary_desc,
        )

        observations.append(
            TimestampedObservation(
                timestamp_seconds=0.0,
                event_type="audio_note",
                description=f"Audio profile: {presence} ({summary_desc})",
                confidence=0.90,
            )
        )

        return audio_metrics, observations, warnings

    def _infer_style_traits(
        self,
        media_info: ReferenceMediaInfo,
        pacing: PacingMetrics,
        visuals: FramingVisualMetrics,
        audio: AudioMetrics,
    ) -> Dict[str, InferredStyleTrait]:
        """Infer high-level editorial style classifications strictly backed by evidence."""
        traits: Dict[str, InferredStyleTrait] = {}

        # 1. Pacing Classification
        asl = pacing.avg_shot_length_seconds
        cpm = pacing.cut_frequency_cpm
        if asl < 2.0:
            pacing_label = "rapid_fire"
        elif asl < 3.5:
            pacing_label = "punchy_dynamic"
        elif asl < 6.0:
            pacing_label = "conversational_moderate"
        else:
            pacing_label = "slow_deliberate"

        pacing_conf = 0.90 if pacing.shot_count >= 5 else (0.75 if pacing.shot_count >= 2 else 0.50)
        traits["pacing_style"] = InferredStyleTrait(
            trait_name="pacing_style",
            value=pacing_label,
            evidence=f"Calculated ASL of {asl:.2f}s with {cpm:.1f} cuts/min across {pacing.shot_count} shots.",
            confidence=pacing_conf,
        )

        # 2. Framing Intent
        traits["framing_intent"] = InferredStyleTrait(
            trait_name="framing_intent",
            value=f"{visuals.orientation}_format",
            evidence=f"Native resolution {media_info.width}x{media_info.height} ({media_info.aspect_ratio}), classified as {visuals.resolution_class}.",
            confidence=1.0,
        )

        # 3. Visual Dynamics
        if visuals.mean_inter_frame_difference_pct >= 10.0 or visuals.high_motion_frame_ratio >= 0.35:
            motion_label = "high_energy_action"
        elif visuals.mean_inter_frame_difference_pct >= 4.0:
            motion_label = "moderate_motion_dynamic"
        else:
            motion_label = "stable_talking_head"

        traits["visual_dynamics"] = InferredStyleTrait(
            trait_name="visual_dynamics",
            value=motion_label,
            evidence=f"Mean inter-frame difference is {visuals.mean_inter_frame_difference_pct:.2f}% (max: {visuals.max_inter_frame_difference_pct:.2f}%), with {visuals.high_motion_frame_ratio:.1%} high-motion transitions.",
            confidence=0.85,
        )

        # 4. Audio Treatment
        if not audio.has_audio:
            audio_label = "silent_video_only"
            audio_ev = "No audio stream detected."
        elif audio.dynamic_range_db is not None and audio.dynamic_range_db >= 14.0:
            audio_label = "dynamic_speech_or_score"
            audio_ev = f"Dynamic range is {audio.dynamic_range_db:.1f} dB with peak at {audio.max_volume_db} dBFS."
        else:
            audio_label = "compressed_consistent_bed"
            audio_ev = f"Dynamic range is {audio.dynamic_range_db or 0.0:.1f} dB with integrated loudness {audio.integrated_loudness_lufs or 0.0} LUFS."

        traits["audio_treatment"] = InferredStyleTrait(
            trait_name="audio_treatment",
            value=audio_label,
            evidence=audio_ev,
            confidence=0.90 if audio.has_audio else 1.0,
        )

        return traits

    def _save_diagnostic_keyframes(
        self,
        video_path: Path,
        cuts: List[float],
        output_dir: Path,
    ) -> List[str]:
        """Save thumbnail images of scene cuts for visual inspection."""
        saved_files: List[str] = []
        if not cuts:
            return saved_files

        output_dir.mkdir(parents=True, exist_ok=True)
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return saved_files

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        try:
            for idx, cut_sec in enumerate(cuts):
                frame_no = int(cut_sec * fps)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
                ret, frame = cap.read()
                if ret and frame is not None:
                    # Save a lightweight thumbnail
                    thumb = cv2.resize(frame, (360, int(360 * frame.shape[0] / frame.shape[1])))
                    fname = f"cut_{idx + 1:02d}_{cut_sec:.2f}s.jpg"
                    target_file = output_dir / fname
                    cv2.imwrite(str(target_file), thumb)
                    saved_files.append(str(target_file))
        finally:
            cap.release()

        return saved_files

    def _write_report(self, report: ReferenceStyleReport, destination: Path) -> None:
        """Serialize and persist the style report as formatted JSON."""
        destination.parent.mkdir(parents=True, exist_ok=True)
        # Convert Pydantic model to JSON string with pretty formatting
        json_str = report.model_dump_json(indent=2)
        destination.write_text(json_str, encoding="utf-8")


def analyze_reference_video(
    video_path: Union[str, Path],
    job_dir: Optional[Union[str, Path]] = None,
    output_path: Optional[Union[str, Path]] = None,
    output_filename: Optional[str] = None,
    keyframes_subfolder: Optional[str] = None,
    scene_threshold: Optional[float] = None,
    extract_keyframe_images: bool = False,
) -> ReferenceStyleReport:
    """Convenience functional wrapper for ReferenceVideoAnalyzer.analyze()."""
    analyzer = ReferenceVideoAnalyzer()
    return analyzer.analyze(
        video_path=video_path,
        job_dir=job_dir,
        output_path=output_path,
        output_filename=output_filename,
        keyframes_subfolder=keyframes_subfolder,
        scene_threshold=scene_threshold,
        extract_keyframe_images=extract_keyframe_images,
    )
