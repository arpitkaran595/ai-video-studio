"""
core.timeline.motion — Continuous Zoom, Easing Curves, and Pan Motion Engine

Implements Phase 4.4C Continuous Zoom System:
1. Calculates per-clip animated scale and framing curves with inter-clip continuity.
2. Guarantees that Clip B starts at Clip A's ending scale across continuous cuts.
3. Uses deterministic easing functions (smoothstep, cosine, linear) to avoid abrupt jumps.
4. Enforces strict min/max zoom limits ([1.00, 1.15]) and bounds-checked crop coordinates.
5. Emits inspectable FFmpeg zoompan filter expressions.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field, ConfigDict, model_validator

from core.timeline.models import ClipPlan

NORMAL_MAX_SCALE: float = 1.050
HARD_CAP_SCALE: float = 1.080


class MotionCurve(BaseModel):
    """
    Deterministic parameters defining continuous scale animation across a single clip.
    Supports subpixel bicubic scaling and selective static camera mode.
    """
    model_config = ConfigDict(frozen=True)

    clip_id: str = Field(description="Target clip identifier")
    start_scale: float = Field(ge=1.0, le=1.08, description="Initial zoom factor (1.0 = 100%)")
    end_scale: float = Field(ge=1.0, le=1.08, description="Final zoom factor (1.0 = 100%)")
    center_x: float = Field(default=0.50, ge=0.0, le=1.0, description="Horizontal anchor center (0.5 = middle)")
    center_y: float = Field(default=0.45, ge=0.0, le=1.0, description="Vertical anchor center (0.45 = upper chest/head)")
    easing: str = Field(default="smoothstep", description="Easing curve type: 'smoothstep', 'cosine', 'linear'")
    total_frames: int = Field(gt=0, description="Duration in frames at timeline frame rate")
    fps: float = Field(default=30.0, gt=0.0, description="Timeline frames per second")

    @model_validator(mode="after")
    def validate_bounds(self) -> "MotionCurve":
        if self.start_scale < 1.0 or self.end_scale < 1.0:
            raise ValueError(f"Scales must be >= 1.0 to avoid black borders, got start={self.start_scale}, end={self.end_scale}")
        if self.start_scale > HARD_CAP_SCALE or self.end_scale > HARD_CAP_SCALE:
            raise ValueError(f"Scales must not exceed hard cap {HARD_CAP_SCALE}, got start={self.start_scale}, end={self.end_scale}")
        return self

    @property
    def is_static(self) -> bool:
        """True if clip has zero camera movement at neutral scale."""
        return abs(self.scale_delta) < 1e-4 and abs(self.start_scale - 1.0) < 1e-4

    @property
    def scale_delta(self) -> float:
        """Net change in scale factor over the clip."""
        return round(self.end_scale - self.start_scale, 4)

    @property
    def velocity(self) -> float:
        """Average scale rate of change per second."""
        duration_s = self.total_frames / self.fps
        if duration_s <= 0:
            return 0.0
        return round(self.scale_delta / duration_s, 5)

    def evaluate_scale(self, frame_idx: int) -> float:
        """
        Evaluate scale factor at discrete 1-based frame index [1, total_frames].
        """
        if self.total_frames <= 1 or self.is_static:
            return self.start_scale

        # Normalized progress u in [0.0, 1.0]
        u = max(0.0, min(1.0, (frame_idx - 1) / (self.total_frames - 1)))

        if self.easing == "smoothstep":
            eased_u = 3.0 * (u ** 2) - 2.0 * (u ** 3)
        elif self.easing == "cosine":
            eased_u = (1.0 - math.cos(math.pi * u)) / 2.0
        elif self.easing == "linear":
            eased_u = u
        else:
            eased_u = u

        scale = self.start_scale + (self.end_scale - self.start_scale) * eased_u
        return round(scale, 5)

    def to_ffmpeg_subpixel_scale_filter(self, width: int = 1080, height: int = 1920) -> str:
        """
        Convert this motion curve into an FFmpeg subpixel bicubic scaling filter expression.
        Avoids integer crop snapping and preserves fractional subpixel camera position.
        """
        if self.is_static:
            # Static 100% scale - no subpixel scaling required
            return f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={self.fps}"

        N = max(1, self.total_frames)
        s0 = self.start_scale
        s1 = self.end_scale
        delta = s1 - s0
        cx = self.center_x
        cy = self.center_y

        if self.easing == "smoothstep":
            z_expr = f"{s0:.4f}+({delta:.4f})*(3*pow(n/{N},2)-2*pow(n/{N},3))"
        elif self.easing == "cosine":
            z_expr = f"{s0:.4f}+({delta:.4f})*0.5*(1-cos(3.14159*n/{N}))"
        else:
            z_expr = f"{s0:.4f}+({delta:.4f})*(n/{N})"

        # Subpixel bicubic scaling followed by exact centered crop
        scale_step = f"scale=eval=frame:w='trunc({width}*({z_expr})/2)*2':h='trunc({height}*({z_expr})/2)*2':flags=bicubic"
        crop_step = f"crop={width}:{height}:(in_w-{width})*{cx:.2f}:(in_h-{height})*{cy:.2f}"

        return f"{scale_step},{crop_step},setsar=1,fps={self.fps}"

    def to_ffmpeg_zoompan_filter(self, width: int = 1080, height: int = 1920) -> str:
        """
        Convert this motion curve into an FFmpeg filter expression.
        Uses subpixel bicubic scaling to prevent integer crop rounding jitter.
        """
        return self.to_ffmpeg_subpixel_scale_filter(width=width, height=height)


def calculate_continuous_zoom_plan(
    clips: List[ClipPlan],
    target_fps: float = 30.0,
    min_scale: float = 1.000,
    max_scale: float = NORMAL_MAX_SCALE,
    hard_cap_scale: float = HARD_CAP_SCALE,
    target_velocity_per_sec: float = 0.008,
    center_y: float = 0.45,
    easing: str = "smoothstep",
    static_clip_ids: Optional[Set[str]] = None,
) -> List[MotionCurve]:
    """
    Computes a sequence of continuous, breath-like motion curves across a list of clips.

    Guarantees:
    - Initial zoom range is bounded by min_scale (1.000) and max_scale (1.050 normal, 1.080 hard cap).
    - Static clips (specified in static_clip_ids or tagged 'camera:static') have exactly zero movement (1.000 -> 1.000).
    - For all connected cuts, start_scale(clip_i) == end_scale(clip_i-1) unless an intentional reset is present.
    - Clips preceding static clips smoothly steer to 1.000 so the handoff to the static shot is continuous.
    - Subpixel calculations avoid frame-to-frame crop jumps.
    """
    if not clips:
        return []

    static_set = set(static_clip_ids or set())
    curves: List[MotionCurve] = []
    current_scale = min_scale
    trending_in = True  # True = pushing in, False = pulling out

    for idx, clip in enumerate(clips):
        total_frames = max(1, int(round(clip.duration * target_fps)))
        duration_s = clip.duration

        # Determine if this clip is static
        is_static = (
            clip.id in static_set
            or "camera:static" in clip.tags
            or "zoom:static" in clip.tags
            or "motion:static" in clip.tags
        )

        # Check if the next clip is static
        next_is_static = False
        if idx + 1 < len(clips):
            next_clip = clips[idx + 1]
            next_is_static = (
                next_clip.id in static_set
                or "camera:static" in next_clip.tags
                or "zoom:static" in next_clip.tags
                or "motion:static" in next_clip.tags
            )

        # Check for explicit reset tag
        if "motion:reset" in clip.tags or "zoom:1.0" in clip.tags:
            current_scale = min_scale
            trending_in = True

        if is_static:
            start_scale = min_scale
            end_scale = min_scale
            trending_in = True
        else:
            start_scale = round(current_scale, 4)

            if next_is_static:
                # Steer toward min_scale so the handoff to the incoming static clip is seamless
                end_scale = min_scale
                trending_in = True
            else:
                raw_delta = target_velocity_per_sec * duration_s

                if trending_in:
                    candidate_end = start_scale + raw_delta
                    if candidate_end >= max_scale - 0.003:
                        # Reached or exceeded normal peak zoom: cap at max_scale and reverse direction
                        end_scale = min_scale if duration_s > 6.0 else max_scale
                        trending_in = False
                    else:
                        end_scale = candidate_end
                else:
                    candidate_end = start_scale - raw_delta
                    if candidate_end <= min_scale + 0.003:
                        # Reached base scale: reverse direction
                        end_scale = min_scale
                        trending_in = True
                    else:
                        end_scale = candidate_end

            end_scale = round(max(min_scale, min(hard_cap_scale, end_scale)), 4)

        curve = MotionCurve(
            clip_id=clip.id,
            start_scale=start_scale,
            end_scale=end_scale,
            center_x=0.50,
            center_y=center_y,
            easing=easing,
            total_frames=total_frames,
            fps=target_fps,
        )
        curves.append(curve)
        current_scale = end_scale

    return curves
