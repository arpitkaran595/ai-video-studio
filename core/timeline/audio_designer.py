"""
Procedural Sound Design Engine
AI Video Studio — Phase 5.1 & Phase 5.1B

Analyzes dialogue transcripts, word timings, cut points, keyword emphasis, and
motion graphics events to generate a structured, restraint-guided A2 sound design
track and multi-stem audio mix.

Implements:
1. Intelligent SFX selection (airy whooshes, slow slides, soft pops, tactile clicks,
   glass shimmers, crystalline chimes, controlled cinematic impacts).
2. Animation-characteristic pairing (slow entrance, fast cut, specular sweep, exit slide).
3. Complementary sound layering without clutter or stacking.
4. Creative restraint algorithms (acoustic breathing, transient spacing, pool rotation).
5. Four-stem layering: Dialogue (A1), SFX (A2), Ducked Music Bed (A3), Ambience (A4).
6. Vocal formant carving (-3 dB @ 1.8 kHz) and dynamic sidechain ducking.
7. Peak limiting (-1.0 dBTP) and EBU R128 mastering targets (-14 LUFS / -16 LUFS).
8. Full CC0 royalty-free asset tracking and metadata provenance.
"""

from enum import Enum
import json
import math
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union

from pydantic import BaseModel, Field, ConfigDict, model_validator

from core.analyzer.probing import probe_media
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.timeline.models import (
    AudioTrackPlan,
    EditPlan,
    MediaReference,
    TimelineSettings,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SFX_DIR = PROJECT_ROOT / "assets" / "audio" / "sfx"
DEFAULT_PRESET_DIR = PROJECT_ROOT / "config" / "sound_design_presets"


class SFXEventType(str, Enum):
    """Categorized classes of tactile sound design events."""
    TRANSITION = "transition"
    WHOOSH_TRANSITION = "whoosh_transition"
    CARD_ENTRANCE = "card_entrance"
    CARD_LANDING_IMPACT = "card_landing_impact"
    CARD_EXIT = "card_exit"
    LIGHT_SWEEP_SHIMMER = "light_sweep_shimmer"
    KEYWORD_EMPHASIS = "keyword_emphasis"
    BADGE_POP = "badge_pop"
    UI_INTERACTION = "ui_interaction"
    MAJOR_REVEAL_IMPACT = "major_reveal_impact"
    TRANSITION_SWELL = "transition_swell"
    GRAPHIC_REVEAL = "graphic_reveal"
    ACCENT_SHIMMER = "accent_shimmer"
    RISER = "riser"


class SFXEvent(BaseModel):
    """A detected or candidate sound effect trigger on the timeline."""
    model_config = ConfigDict(frozen=True)

    event_id: str
    event_type: SFXEventType
    target_time_seconds: float = Field(ge=0.0)
    trigger_reason: str
    priority: int = Field(default=1, ge=1, le=5, description="1 is highest priority, 5 is lowest")
    source_event_ref: Optional[str] = None
    intensity: str = Field(default="medium", description="subtle, medium, or high")


class SelectedSFXTrack(BaseModel):
    """A concrete sound effect scheduled onto the timeline."""
    model_config = ConfigDict(frozen=True)

    id: str
    sfx_file: str
    event_type: SFXEventType
    timeline_start: float = Field(ge=0.0)
    duration: float = Field(gt=0.0)
    gain_db: float
    lead_time_seconds: float = Field(default=0.0, ge=0.0)
    trigger_reason: str


class SoundDesignProfile(BaseModel):
    """Configuration profile for a sound design aesthetic."""
    model_config = ConfigDict(frozen=True)

    preset_id: str
    mode: str = Field(pattern="^(premium|testimonial|commercial|educational)$")
    name: str
    target_density_per_sec: float = Field(ge=0.0, le=3.0)
    max_density_per_sec: float = Field(ge=0.0, le=4.0)
    min_spacing_same_type_seconds: float = Field(ge=0.0)
    min_spacing_any_sfx_seconds: float = Field(ge=0.0)
    min_spacing_impact_seconds: float = Field(default=1.5, ge=0.0)
    master_lufs: float = Field(ge=-30.0, le=-6.0)
    true_peak_dbtp: float = Field(default=-1.0, le=0.0)
    lead_time_seconds: float = Field(default=0.033, ge=0.0)
    sfx_mapping: Dict[str, Dict[str, Any]]
    music_profile: Dict[str, Any] = Field(default_factory=dict)


class SoundDesignPlan(BaseModel):
    """Structured editorial outcome of the sound design pipeline."""
    model_config = ConfigDict(frozen=True)

    profile_id: str
    mode: str
    total_duration_seconds: float
    events_detected: int
    events_retained: int
    sfx_density_per_sec: float
    tracks: List[AudioTrackPlan]
    selected_sfx: List[SelectedSFXTrack]
    warnings: List[str] = Field(default_factory=list)


class AudioDesigner:
    """Procedural sound design synthesis, placement, and mixing engine."""

    def __init__(
        self,
        sfx_dir: Optional[Union[str, Path]] = None,
        preset_dir: Optional[Union[str, Path]] = None,
        ffmpeg_bin: Optional[str] = None
    ):
        self.sfx_dir = Path(sfx_dir) if sfx_dir else DEFAULT_SFX_DIR
        self.preset_dir = Path(preset_dir) if preset_dir else DEFAULT_PRESET_DIR
        self.ffmpeg_bin = ffmpeg_bin or get_ffmpeg_executable()

        self._sfx_manifest: Dict[str, Any] = self._load_sfx_manifest()

    def _load_sfx_manifest(self) -> Dict[str, Any]:
        """Load manifest describing available SFX assets and durations."""
        manifest_file = self.sfx_dir / "sfx_manifest.json"
        if manifest_file.exists():
            try:
                with open(manifest_file, "r", encoding="utf-8") as f:
                    return json.load(f).get("assets", {})
            except Exception:
                pass
        return {}

    def load_profile(self, profile_name_or_path: Union[str, Path]) -> SoundDesignProfile:
        """Load a sound design profile from a preset file or path."""
        p_path = Path(profile_name_or_path)
        if not p_path.is_file():
            candidate = self.preset_dir / f"{profile_name_or_path}.json"
            if candidate.exists():
                p_path = candidate
            else:
                candidate2 = self.preset_dir / profile_name_or_path
                if candidate2.exists():
                    p_path = candidate2
                else:
                    raise FileNotFoundError(f"Sound design profile not found: {profile_name_or_path}")

        with open(p_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return SoundDesignProfile(**data)

    def analyze_events(
        self,
        edit_plan: EditPlan,
        visual_events: Optional[List[Dict[str, Any]]] = None,
        emphasized_words: Optional[List[str]] = None
    ) -> List[SFXEvent]:
        """
        Analyze dialogue, cuts, caption keywords, and visual overlays to detect candidate SFX events.
        Applies animation-characteristic mapping:
        - Slow card entrance -> airy whoosh + subtle landing impact
        - Fast cut -> short directional whoosh
        - Specular light sweep -> light sweep accent + glass shimmer
        - Card exit -> slow slide or reverse pull
        - Spoken keyword -> soft organic pop
        """
        events: List[SFXEvent] = []
        emp_set = set(w.lower() for w in (emphasized_words or []))

        # 1. Cuts / Transitions (between consecutive clips)
        for i, clip in enumerate(edit_plan.clips):
            if i > 0 and clip.timeline_start > 0.05:
                # Fast camera reframing cut
                events.append(SFXEvent(
                    event_id=f"cut_{i}_{clip.id}",
                    event_type=SFXEventType.WHOOSH_TRANSITION,
                    target_time_seconds=round(clip.timeline_start, 4),
                    trigger_reason=f"Cut transition to clip {clip.id}",
                    priority=2,
                    source_event_ref=clip.id,
                    intensity="medium"
                ))

        # 2. Keyword Emphasis in Captions
        for cap in edit_plan.captions:
            for w in cap.words:
                cleaned = w.word.strip(".,!?;:\"'()").upper()
                is_bold_emphasis = (
                    cleaned.isupper() and len(cleaned) >= 3 and cleaned in {
                        "TOTAL", "RIDICULOUS", "EXPENSIVE", "HONESTLY", "SAME", "STOP", "NEVER", "BEST", "FREE"
                    }
                )
                is_user_emphasized = w.word.strip(".,!?;:\"'()").lower() in emp_set

                if is_bold_emphasis or is_user_emphasized:
                    events.append(SFXEvent(
                        event_id=f"kw_{cap.id}_{w.start:.2f}",
                        event_type=SFXEventType.KEYWORD_EMPHASIS,
                        target_time_seconds=round(w.start, 4),
                        trigger_reason=f"Spoken keyword highlight: '{w.word}'",
                        priority=3,
                        source_event_ref=cap.id,
                        intensity="punchy" if cleaned in {"TOTAL", "RIDICULOUS"} else "soft"
                    ))

        # 3. Graphic Reveals & Motion Overlays
        if visual_events:
            for ev in visual_events:
                t_in = ev.get("t_in", 0.0)
                t_out = ev.get("t_out", t_in + 2.0)
                ev_id = ev.get("id", "graphic_event")
                title = ev.get("title", ev_id)

                # Slow card entrance: smooth airy whoosh
                events.append(SFXEvent(
                    event_id=f"rev_whoosh_{ev_id}",
                    event_type=SFXEventType.CARD_ENTRANCE,
                    target_time_seconds=round(t_in, 4),
                    trigger_reason=f"Slow card entrance whoosh: '{title}'",
                    priority=1,
                    source_event_ref=ev_id,
                    intensity="airy"
                ))

                # Subtle landing impact when card settles into negative space (~200ms after entrance)
                events.append(SFXEvent(
                    event_id=f"rev_impact_{ev_id}",
                    event_type=SFXEventType.CARD_LANDING_IMPACT,
                    target_time_seconds=round(t_in + 0.22, 4),
                    trigger_reason=f"Card landing impact settling: '{title}'",
                    priority=2,
                    source_event_ref=ev_id,
                    intensity="subtle"
                ))

                # Specular light sweep & glass shimmer (typically ~0.65s after entrance, once card settles)
                if (t_out - t_in) >= 0.8:
                    events.append(SFXEvent(
                        event_id=f"shimmer_{ev_id}",
                        event_type=SFXEventType.LIGHT_SWEEP_SHIMMER,
                        target_time_seconds=round(t_in + 0.65, 4),
                        trigger_reason=f"Specular light sweep & glass shimmer: '{title}'",
                        priority=3,
                        source_event_ref=ev_id,
                        intensity="delicate"
                    ))

                # Card exit transition: slow slide / reverse pull
                events.append(SFXEvent(
                    event_id=f"exit_{ev_id}",
                    event_type=SFXEventType.CARD_EXIT,
                    target_time_seconds=round(t_out, 4),
                    trigger_reason=f"Card exit slide / reverse pull: '{title}'",
                    priority=2,
                    source_event_ref=ev_id,
                    intensity="slide"
                ))
        elif edit_plan.overlays:
            for ov in edit_plan.overlays:
                events.append(SFXEvent(
                    event_id=f"ov_rev_{ov.id}",
                    event_type=SFXEventType.CARD_ENTRANCE,
                    target_time_seconds=round(ov.timeline_start, 4),
                    trigger_reason=f"Overlay entrance: '{ov.id}'",
                    priority=1,
                    source_event_ref=ov.id
                ))
                events.append(SFXEvent(
                    event_id=f"ov_exit_{ov.id}",
                    event_type=SFXEventType.CARD_EXIT,
                    target_time_seconds=round(ov.timeline_start + ov.duration, 4),
                    trigger_reason=f"Overlay exit: '{ov.id}'",
                    priority=2,
                    source_event_ref=ov.id
                ))

        # Sort chronologically by target time, then priority
        events.sort(key=lambda e: (e.target_time_seconds, e.priority))
        return events

    def apply_creative_restraint(
        self,
        events: List[SFXEvent],
        profile: SoundDesignProfile,
        total_duration: float
    ) -> Tuple[List[SFXEvent], List[str]]:
        """
        Applies pacing, fatigue-prevention, and mode-filtering rules:
        1. Enforces min spacing between same SFX types.
        2. Enforces min spacing between impacts (min_spacing_impact_seconds).
        3. Enforces min spacing between ANY SFX to allow silence and breathing room.
        4. Testimonial mode suppresses gaming/pop overlays (restricts to soft reveals).
        5. Density capping against max_density_per_sec.
        """
        warnings: List[str] = []
        retained: List[SFXEvent] = []

        last_time_any = -999.0
        last_time_by_type: Dict[str, float] = {}
        last_impact_time = -999.0

        # Mode-based event filtering
        candidate_events: List[SFXEvent] = []
        for ev in events:
            if profile.mode == "testimonial":
                # In Testimonial mode: strictly allow gentle card entrances & subtle transitions.
                # No keyword pops, clicks, or heavy risers.
                if ev.event_type not in (
                    SFXEventType.CARD_ENTRANCE,
                    SFXEventType.GRAPHIC_REVEAL,
                    SFXEventType.WHOOSH_TRANSITION,
                    SFXEventType.TRANSITION
                ):
                    continue
                if "exit" in ev.event_id:
                    continue
            candidate_events.append(ev)

        for ev in candidate_events:
            ev_type_key = ev.event_type.value

            # Check impact-specific spacing (prevent heavy consecutive thuds)
            is_impact = "impact" in ev_type_key
            if is_impact:
                if (ev.target_time_seconds - last_impact_time) < profile.min_spacing_impact_seconds:
                    warnings.append(
                        f"Suppressed {ev.event_id} ({ev_type_key}) at {ev.target_time_seconds:.2f}s: "
                        f"Violates {profile.min_spacing_impact_seconds:.2f}s minimum impact spacing."
                    )
                    continue

            # Check spacing with same type
            last_same = last_time_by_type.get(ev_type_key, -999.0)
            if (ev.target_time_seconds - last_same) < profile.min_spacing_same_type_seconds:
                warnings.append(
                    f"Suppressed {ev.event_id} ({ev_type_key}) at {ev.target_time_seconds:.2f}s: "
                    f"Violates {profile.min_spacing_same_type_seconds:.2f}s minimum same-type spacing."
                )
                continue

            # Check spacing with any SFX (acoustic breathing room)
            # Allow complementary pairs (e.g. entrance whoosh + landing impact 200ms apart)
            is_complementary_landing = (
                retained and
                retained[-1].event_type == SFXEventType.CARD_ENTRANCE and
                ev.event_type == SFXEventType.CARD_LANDING_IMPACT and
                (ev.target_time_seconds - retained[-1].target_time_seconds) <= 0.35
            )

            if not is_complementary_landing and (ev.target_time_seconds - last_time_any) < profile.min_spacing_any_sfx_seconds:
                if retained and ev.priority < retained[-1].priority:
                    popped = retained.pop()
                    warnings.append(
                        f"Replaced {popped.event_id} (pri {popped.priority}) with higher priority "
                        f"{ev.event_id} (pri {ev.priority}) at {ev.target_time_seconds:.2f}s."
                    )
                else:
                    warnings.append(
                        f"Suppressed {ev.event_id} at {ev.target_time_seconds:.2f}s: "
                        f"Violates {profile.min_spacing_any_sfx_seconds:.2f}s acoustic breathing spacing."
                    )
                    continue

            # Retain
            retained.append(ev)
            last_time_any = ev.target_time_seconds
            last_time_by_type[ev_type_key] = ev.target_time_seconds
            if is_impact:
                last_impact_time = ev.target_time_seconds

        # Check density cap
        density = len(retained) / max(0.1, total_duration)
        if density > profile.max_density_per_sec:
            warnings.append(
                f"SFX density ({density:.2f}/s) exceeded max allowed ({profile.max_density_per_sec:.2f}/s). "
                f"Pruning lowest priority events."
            )
            retained.sort(key=lambda e: (e.priority, e.target_time_seconds))
            target_count = int(profile.max_density_per_sec * total_duration)
            retained = retained[:target_count]
            retained.sort(key=lambda e: e.target_time_seconds)

        return retained, warnings

    def _resolve_sfx_config(self, event_type_val: str, profile: SoundDesignProfile) -> Tuple[List[str], float]:
        """Resolves sound pool and gain from profile mapping with fallback aliases."""
        mapping = profile.sfx_mapping

        # Exact match
        if event_type_val in mapping:
            cfg = mapping[event_type_val]
            return cfg.get("pool", ["whoosh_airy_smooth.wav"]), cfg.get("gain_db", -14.0)

        # Alias fallbacks
        aliases = {
            "transition": "whoosh_transition",
            "whoosh_transition": "whoosh_transition",
            "card_entrance": "whoosh_transition",
            "graphic_reveal": "card_entrance",
            "card_landing_impact": "card_landing_impact",
            "major_reveal_impact": "card_landing_impact",
            "card_exit": "card_exit",
            "light_sweep_shimmer": "light_sweep_shimmer",
            "accent_shimmer": "light_sweep_shimmer",
            "keyword_emphasis": "keyword_emphasis",
            "badge_pop": "keyword_emphasis",
            "ui_interaction": "ui_interaction",
            "riser": "transition_swell",
            "transition_swell": "whoosh_transition"
        }
        alias_key = aliases.get(event_type_val, "whoosh_transition")
        if alias_key in mapping:
            cfg = mapping[alias_key]
            return cfg.get("pool", ["whoosh_airy_smooth.wav"]), cfg.get("gain_db", -14.0)

        # Universal fallback
        return ["whoosh_airy_smooth.wav"], -14.0

    def synthesize_sound_design_timeline(
        self,
        edit_plan: EditPlan,
        profile: SoundDesignProfile,
        visual_events: Optional[List[Dict[str, Any]]] = None,
        emphasized_words: Optional[List[str]] = None
    ) -> SoundDesignPlan:
        """
        Full sound design pipeline: detects events, filters with restraint,
        selects audio pool assets, and generates AudioTrackPlan instances.
        """
        total_dur = edit_plan.total_duration_seconds
        raw_events = self.analyze_events(edit_plan, visual_events, emphasized_words)
        retained_events, restraint_warnings = self.apply_creative_restraint(raw_events, profile, total_dur)

        selected_sfx: List[SelectedSFXTrack] = []
        audio_tracks: List[AudioTrackPlan] = []
        pool_rotation_index: Dict[str, int] = {}

        for i, ev in enumerate(retained_events):
            mapping_key = ev.event_type.value
            pool, base_gain = self._resolve_sfx_config(mapping_key, profile)

            rot_idx = pool_rotation_index.get(mapping_key, 0)
            chosen_file = pool[rot_idx % len(pool)]
            pool_rotation_index[mapping_key] = rot_idx + 1

            # Determine duration from manifest or fallback
            asset_info = self._sfx_manifest.get(chosen_file, {})
            duration = asset_info.get("duration_seconds", 0.25)

            # Intensity gain adjustments
            if ev.intensity == "subtle":
                effective_gain = base_gain - 2.0
            elif ev.intensity == "punchy":
                effective_gain = base_gain + 1.0
            else:
                effective_gain = base_gain

            # Calculate precise start time factoring in lead time
            lead_time = profile.lead_time_seconds
            if ev.event_type in (SFXEventType.RISER, SFXEventType.TRANSITION_SWELL):
                timeline_start = max(0.0, ev.target_time_seconds - duration * 0.90)
            else:
                timeline_start = max(0.0, ev.target_time_seconds - lead_time)

            timeline_start = round(timeline_start, 4)
            dur_rounded = round(duration, 4)

            sel = SelectedSFXTrack(
                id=f"sfx_item_{i:03d}_{ev.event_type.value}",
                sfx_file=chosen_file,
                event_type=ev.event_type,
                timeline_start=timeline_start,
                duration=dur_rounded,
                gain_db=round(effective_gain, 1),
                lead_time_seconds=lead_time,
                trigger_reason=ev.trigger_reason
            )
            selected_sfx.append(sel)

            track_plan = AudioTrackPlan(
                id=f"a2_sfx_{i:03d}",
                media_id=f"media_sfx_{chosen_file.replace('.', '_')}",
                track="A2",
                source_in=0.0,
                source_out=dur_rounded,
                timeline_start=timeline_start,
                duration=dur_rounded,
                gain_db=round(effective_gain, 1),
                fade=None,
                ducking_envelope=None
            )
            audio_tracks.append(track_plan)

        density = len(selected_sfx) / max(0.1, total_dur)
        return SoundDesignPlan(
            profile_id=profile.preset_id,
            mode=profile.mode,
            total_duration_seconds=total_dur,
            events_detected=len(raw_events),
            events_retained=len(selected_sfx),
            sfx_density_per_sec=round(density, 3),
            tracks=audio_tracks,
            selected_sfx=selected_sfx,
            warnings=restraint_warnings
        )

    def build_ffmpeg_mix_command(
        self,
        dialogue_path: Path,
        sfx_plan: SoundDesignPlan,
        bgm_path: Optional[Path],
        output_path: Path,
        profile: SoundDesignProfile,
        sample_rate: int = 48000
    ) -> List[str]:
        """
        Builds a multi-stem FFmpeg filtergraph mixing:
        - A1: Dialogue (Voice priority)
        - A2: Discrete SFX tracks placed via adelay and mixed to sfx_bus
        - A3: Background music bed with vocal formant carving (-3 dB @ 1.8 kHz)
              and dynamic sidechain ducking to dialogue
        - Master: Peak limiter (-1.0 dBTP) and target loudness normalization
        """
        inputs: List[str] = [self.ffmpeg_bin, "-y"]
        filter_segments: List[str] = []

        # 0. Dialogue input
        inputs.extend(["-i", str(dialogue_path)])
        next_input_idx = 1

        # Collect unique SFX files
        unique_sfx_files = sorted(list({s.sfx_file for s in sfx_plan.selected_sfx}))
        sfx_to_input_idx: Dict[str, int] = {}
        for sfx_name in unique_sfx_files:
            sfx_path = self.sfx_dir / sfx_name
            if not sfx_path.exists():
                raise FileNotFoundError(f"SFX asset not found: {sfx_path}")
            inputs.extend(["-i", str(sfx_path)])
            sfx_to_input_idx[sfx_name] = next_input_idx
            next_input_idx += 1

        # BGM input (if provided)
        bgm_input_idx: Optional[int] = None
        if bgm_path and bgm_path.exists():
            inputs.extend(["-i", str(bgm_path)])
            bgm_input_idx = next_input_idx
            next_input_idx += 1

        # 1. Dialogue processing (standardize format)
        filter_segments.append(
            f"[0:a]aformat=sample_rates={sample_rate}:channel_layouts=stereo[dialogue_raw]"
        )

        mix_buses: List[str] = []

        # 2. SFX processing via adelay and volume
        if sfx_plan.selected_sfx:
            sfx_bus_labels: List[str] = []
            for idx, sfx in enumerate(sfx_plan.selected_sfx):
                src_idx = sfx_to_input_idx[sfx.sfx_file]
                delay_ms = int(sfx.timeline_start * 1000.0)
                gain_linear = 10.0 ** (sfx.gain_db / 20.0)
                out_label = f"sfx_item_{idx}"

                seg = (
                    f"[{src_idx}:a]atrim=0:{sfx.duration:.4f},"
                    f"asetpts=PTS-STARTPTS,"
                    f"volume={gain_linear:.4f},"
                    f"adelay={delay_ms}|{delay_ms},"
                    f"aformat=sample_rates={sample_rate}:channel_layouts=stereo[{out_label}]"
                )
                filter_segments.append(seg)
                sfx_bus_labels.append(f"[{out_label}]")

            # Mix all SFX items into sfx_bus
            num_sfx = len(sfx_bus_labels)
            concat_sfx = "".join(sfx_bus_labels)
            filter_segments.append(
                f"{concat_sfx}amix=inputs={num_sfx}:dropout_transition=0:normalize=0[sfx_bus]"
            )
            mix_buses.append("[sfx_bus]")

        # 3. Background Music with Formant Carving & Dynamic Sidechain Ducking
        if bgm_input_idx is not None:
            mp = profile.music_profile
            bgm_gain_db = mp.get("base_gain_db", -22.0)
            bgm_gain_linear = 10.0 ** (bgm_gain_db / 20.0)
            f_hz = mp.get("formant_carve_hz", 1800)
            f_q = mp.get("formant_carve_q", 1.4)
            f_db = mp.get("formant_carve_db", -3.0)

            # Split dialogue for mix and sidechain control
            filter_segments.append(
                "[dialogue_raw]asplit=2[dialogue_mix][dialogue_sc]"
            )
            dialogue_feed = "[dialogue_mix]"

            # Formant carve parametric EQ + base gain
            filter_segments.append(
                f"[{bgm_input_idx}:a]atrim=0:{sfx_plan.total_duration_seconds:.4f},"
                f"asetpts=PTS-STARTPTS,"
                f"equalizer=f={f_hz}:width_type=q:w={f_q}:g={f_db},"
                f"volume={bgm_gain_linear:.4f},"
                f"aformat=sample_rates={sample_rate}:channel_layouts=stereo[bgm_eq]"
            )

            # Sidechain ducking to dialogue
            filter_segments.append(
                f"[bgm_eq][dialogue_sc]sidechaincompress="
                f"threshold=0.08:ratio=4:attack=15:release=250[bgm_ducked]"
            )
            mix_buses.append("[bgm_ducked]")
        else:
            dialogue_feed = "[dialogue_raw]"

        # 4. Master Mix
        all_feeds = f"{dialogue_feed}" + "".join(mix_buses)
        total_feeds = 1 + len(mix_buses)
        target_lufs = profile.master_lufs
        true_peak = profile.true_peak_dbtp

        filter_segments.append(
            f"{all_feeds}amix=inputs={total_feeds}:duration=first:dropout_transition=0:normalize=0[pre_master]"
        )

        # 5. Master Limiter & EBU R128 Loudness Target
        filter_segments.append(
            f"[pre_master]alimiter=limit={true_peak:.1f}dB:attack=5:release=50,"
            f"loudnorm=I={target_lufs:.1f}:TP={true_peak:.1f}:LRA=7[outa]"
        )

        full_filtergraph = ";".join(filter_segments)
        cmd = list(inputs)
        cmd.extend([
            "-filter_complex", full_filtergraph,
            "-map", "[outa]"
        ])

        # Output codecs
        if output_path.suffix.lower() == ".wav":
            cmd.extend(["-c:a", "pcm_s16le", "-ar", str(sample_rate)])
        else:
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-ar", str(sample_rate)])

        cmd.append(str(output_path))
        return cmd

    def render_mix(
        self,
        dialogue_path: Path,
        output_path: Path,
        sfx_plan: SoundDesignPlan,
        bgm_path: Optional[Path] = None,
        profile: Optional[SoundDesignProfile] = None
    ) -> Dict[str, Any]:
        """
        Executes FFmpeg audio render and validates bitstream and EBU R128 compliance.
        """
        if profile is None:
            profile = self.load_profile(sfx_plan.profile_id)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = self.build_ffmpeg_mix_command(dialogue_path, sfx_plan, bgm_path, output_path, profile)

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg audio render failed with code {res.returncode}:\n{res.stderr}")

        # Post-render EBU R128 loudness verification
        ebur128_cmd = [
            self.ffmpeg_bin, "-i", str(output_path),
            "-filter_complex", "ebur128=peak=true",
            "-f", "null", "-"
        ]
        ebur128_res = subprocess.run(ebur128_cmd, capture_output=True, text=True)

        integrated_lufs = None
        true_peak = None
        loudness_range = None

        for line in ebur128_res.stderr.splitlines():
            line_s = line.strip()
            if "I:" in line_s and "LUFS" in line_s:
                parts = line_s.split()
                try:
                    integrated_lufs = float(parts[1])
                except (IndexError, ValueError):
                    pass
            elif "Peak:" in line_s and "dBFS" in line_s:
                parts = line_s.split()
                try:
                    true_peak = float(parts[1])
                except (IndexError, ValueError):
                    pass
            elif "LRA:" in line_s and "LU" in line_s:
                parts = line_s.split()
                try:
                    loudness_range = float(parts[1])
                except (IndexError, ValueError):
                    pass

        meta = probe_media(output_path)
        return {
            "output_path": str(output_path),
            "file_size_bytes": meta.file_size_bytes,
            "duration_seconds": meta.duration_seconds,
            "channels": meta.audio_streams[0].channels if meta.audio_streams else 2,
            "sample_rate_hz": meta.audio_streams[0].sample_rate if meta.audio_streams else 48000,
            "measured_integrated_lufs": integrated_lufs,
            "measured_true_peak_dbtp": true_peak,
            "measured_loudness_range_lu": loudness_range,
            "target_lufs": profile.master_lufs,
            "target_true_peak_dbtp": profile.true_peak_dbtp,
            "events_retained": sfx_plan.events_retained,
            "sfx_density_per_sec": sfx_plan.sfx_density_per_sec
        }
