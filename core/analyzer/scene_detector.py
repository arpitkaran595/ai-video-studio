"""
core.analyzer.scene_detector — PySceneDetect Wrapper for Cut Point Analysis

Extracts visual scene transitions and candidate editorial cut points from video files
using PySceneDetect without mutating source media.
"""

import math
from pathlib import Path
from typing import Any, List, Optional, Union

from scenedetect import ContentDetector, detect

from core.analyzer.probing import MediaNotFoundError


class SceneDetectionError(Exception):
    """Raised when scene detection analysis fails on input video."""
    pass


def detect_scenes(
    video_path: Union[str, Path],
    threshold: float = 27.0,
    min_scene_len_frames: int = 15,
) -> List[float]:
    """
    Detect cut points in a video file using PySceneDetect ContentDetector.

    Args:
        video_path: Path to the video file to analyze.
        threshold: Sensitivity threshold for content changes (lower = more sensitive).
        min_scene_len_frames: Minimum length of a scene in frames.

    Returns:
        List of cut point timestamps in seconds (strictly positive, excluding 0.0).

    Raises:
        MediaNotFoundError: If the input video file does not exist on disk.
        SceneDetectionError: If PySceneDetect fails to open or process the video.
    """
    path = Path(video_path).resolve()
    if not path.is_file():
        raise MediaNotFoundError(f"Video file not found for scene detection: {path}")

    try:
        detector = ContentDetector(
            threshold=threshold,
            min_scene_len=min_scene_len_frames,
        )
        scene_list = detect(str(path), detector)
    except Exception as exc:
        raise SceneDetectionError(f"PySceneDetect execution failed on '{path}': {exc}") from exc

    cut_points: List[float] = []
    # scene_list is a list of (start_timecode, end_timecode) pairs
    # For scenes after the initial one, start_timecode represents a cut boundary
    for idx, (start_tc, _end_tc) in enumerate(scene_list):
        if idx > 0 and start_tc.seconds > 0.0:
            cut_points.append(round(float(start_tc.seconds), 4))

    return cut_points


def detect_candidate_cuts(
    video_path: Union[str, Path],
    threshold: float = 27.0,
    min_scene_len_frames: int = 15,
    source_name: str = "scenedetect",
) -> List[Any]:
    """
    Detect visual scene cuts and return them as canonical CandidateCutPoint models.

    Args:
        video_path: Path to the video file to analyze.
        threshold: Sensitivity threshold for content changes.
        min_scene_len_frames: Minimum scene length in frames.
        source_name: Tag identifying the detection source.

    Returns:
        List of CandidateCutPoint models sorted chronologically.
    """
    cuts = detect_scenes(
        video_path=video_path,
        threshold=threshold,
        min_scene_len_frames=min_scene_len_frames,
    )
    from core.timeline.converters import scene_cuts_to_candidate_points
    return scene_cuts_to_candidate_points(cuts, source_name=source_name)
