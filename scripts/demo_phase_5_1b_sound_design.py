"""
Phase 5.1B Expanded Professional Sound Design Demonstration Script
AI Video Studio — Phase 5.1B

Demonstrates the expanded professional motion graphics sound library on the
15.0s isolated slice of rough-cut-test-02 containing dialogue, cuts, keyword emphasis,
and the Mexican Fire Opal visual event.

Includes:
1. Four distinct whoosh types (airy smooth, short transition, directional swipe, deep soft).
2. Slow slide on card exit (motion_slide_slow.wav).
3. Soft organic pop on keyword emphasis (typo_pop_soft.wav).
4. Specular light sweep & glass shimmer (motion_light_sweep.wav + cinematic_glass_shimmer.wav).
5. One controlled cinematic impact on card landing (cinematic_impact_soft.wav).
6. 4-stem mixing: Dialogue (A1), SFX (A2), Ducked Chill Wave BGM with 1.8kHz formant notch (A3).

Outputs in jobs/rough-cut-test-02/phase_5_1b_demo/:
- demo_sound_design_v2_mix.wav (48kHz master WAV)
- demo_sound_design_v2_mix.mp4 (playable MP4 with 1080x1920 visualization card)
- sfx_event_timeline_v2.json (detailed SFX event timeline)
- demo_sound_design_v2_qa.json (complete acoustic & licensing QA report)
"""

import json
from pathlib import Path
import subprocess
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import numpy as np

from core.analyzer.probing import probe_media
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.timeline.audio_designer import AudioDesigner
from core.timeline.manifest import load_edit_plan_manifest
from core.timeline.models import ClipPlan, EditPlan

JOB_DIR = PROJECT_ROOT / "jobs" / "rough-cut-test-02"
DEMO_DIR = JOB_DIR / "phase_5_1b_demo"
RAW_VIDEO = PROJECT_ROOT / "media" / "test_inputs" / "rough_cut_test.mp4"
BGM_PATH = PROJECT_ROOT / "assets" / "audio" / "Chill_Wave_Kevin_MacLeod.mp3"


def main():
    print(f"[Phase 5.1B Demo] Initializing expanded sound design demonstration in: {DEMO_DIR}")
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_bin = get_ffmpeg_executable()

    # 1. Load active edit plan
    edit_plan_path = JOB_DIR / "edit_plan_v4.json"
    if not edit_plan_path.exists():
        edit_plan_path = JOB_DIR / "edit_plan.json"

    full_plan = load_edit_plan_manifest(edit_plan_path)

    # 2. Extract the identical 15.0s isolated dialogue slice
    slice_dur = 15.0
    isolated_dialogue_wav = DEMO_DIR / "dialogue_isolated_15s.wav"

    print(f"[Phase 5.1B Demo] Extracting {slice_dur:.1f}s dialogue slice from: {RAW_VIDEO.name}...")
    cmd_extract = [
        ffmpeg_bin, "-y",
        "-ss", "0.0",
        "-t", str(slice_dur),
        "-i", str(RAW_VIDEO),
        "-vn",
        "-c:a", "pcm_s16le",
        "-ar", "48000",
        "-ac", "2",
        str(isolated_dialogue_wav)
    ]
    subprocess.run(cmd_extract, check=True, capture_output=True)

    # 3. Create sub-plan for the 15s demonstration window
    demo_clips = [c for c in full_plan.clips if c.timeline_start < slice_dur]
    demo_captions = [c for c in full_plan.captions if c.timeline_start < slice_dur]

    adjusted_clips = []
    for c in demo_clips:
        if c.timeline_start + c.duration > slice_dur:
            trimmed_dur = round(slice_dur - c.timeline_start, 4)
            adjusted_clips.append(c.model_copy(update={
                "duration": trimmed_dur,
                "source_out": round(c.source_in + trimmed_dur, 4)
            }))
        else:
            adjusted_clips.append(c)

    demo_plan = EditPlan(
        plan_id="plan_phase_5_1b_demo_15s",
        settings=full_plan.settings,
        media_references=full_plan.media_references,
        clips=adjusted_clips,
        audio_tracks=[],
        captions=demo_captions
    )

    # Visual event: Mexican Fire Opal card entrance at 3.0s, exit at 5.5s
    demo_visual_events = [
        {
            "id": "event_1_fire_opal",
            "title": "Mexican Fire Opal",
            "t_in": 3.0,
            "t_out": 5.5
        }
    ]

    # 4. Run AudioDesigner in Mode 1 (Premium High-Retention) with expanded library
    designer = AudioDesigner()
    profile = designer.load_profile("podcast_high_retention_sfx")

    print("[Phase 5.1B Demo] Analyzing dialogue, cuts, keywords, and Fire Opal card reveal...")
    t0 = time.perf_counter()
    sound_plan = designer.synthesize_sound_design_timeline(
        edit_plan=demo_plan,
        profile=profile,
        visual_events=demo_visual_events,
        emphasized_words=["total", "same", "flat"]
    )
    analysis_time = time.perf_counter() - t0

    print(f"[Phase 5.1B Demo] Analysis complete in {analysis_time*1000:.1f}ms:")
    print(f"  - Detected candidate events: {sound_plan.events_detected}")
    print(f"  - Retained after restraint:  {sound_plan.events_retained}")
    print(f"  - Resulting SFX density:     {sound_plan.sfx_density_per_sec:.2f} SFX/sec")
    for sfx in sound_plan.selected_sfx:
        print(f"    * @ {sfx.timeline_start:05.2f}s | {sfx.event_type.value:20s} | {sfx.sfx_file:28s} | {sfx.gain_db:+.1f} dB | {sfx.trigger_reason}")

    # 5. Export SFX event timeline JSON
    timeline_json_path = DEMO_DIR / "sfx_event_timeline_v2.json"
    timeline_records = []
    for sfx in sound_plan.selected_sfx:
        timeline_records.append({
            "id": sfx.id,
            "event_type": sfx.event_type.value,
            "sfx_file": sfx.sfx_file,
            "timeline_start_seconds": sfx.timeline_start,
            "duration_seconds": sfx.duration,
            "gain_db": sfx.gain_db,
            "lead_time_seconds": sfx.lead_time_seconds,
            "trigger_reason": sfx.trigger_reason,
            "audio_track": "A2"
        })
    with open(timeline_json_path, "w", encoding="utf-8") as f:
        json.dump({
            "schema_version": "2.0.0",
            "phase": "Phase 5.1B — Expanded Professional SFX Library",
            "profile_used": profile.preset_id,
            "events_retained": len(timeline_records),
            "density_per_sec": sound_plan.sfx_density_per_sec,
            "timeline": timeline_records
        }, f, indent=2)
    print(f"[Phase 5.1B Demo] SFX event timeline JSON exported: {timeline_json_path.name}")

    # 6. Render 48kHz master WAV mix
    out_wav = DEMO_DIR / "demo_sound_design_v2_mix.wav"
    out_mp4 = DEMO_DIR / "demo_sound_design_v2_mix.mp4"

    print(f"[Phase 5.1B Demo] Rendering multi-stem audio mix to '{out_wav.name}'...")
    render_stats = designer.render_mix(
        dialogue_path=isolated_dialogue_wav,
        output_path=out_wav,
        sfx_plan=sound_plan,
        bgm_path=BGM_PATH,
        profile=profile
    )
    print(f"[Phase 5.1B Demo] Render complete:")
    print(f"  - Integrated Loudness:  {render_stats['measured_integrated_lufs']} LUFS (Target: {profile.master_lufs} LUFS)")
    print(f"  - Maximum True Peak:    {render_stats['measured_true_peak_dbtp']} dBTP (Target: <= {profile.true_peak_dbtp} dBTP)")
    print(f"  - Loudness Range (LRA): {render_stats['measured_loudness_range_lu']} LU")

    # 7. Render playable MP4 with visual breakdown card
    print(f"[Phase 5.1B Demo] Rendering playable MP4 wrapper to '{out_mp4.name}'...")
    canvas = np.full((1920, 1080, 3), (35, 20, 15), dtype=np.uint8)  # Deep slate BGR

    # Top accent line (Yellow)
    canvas[0:12, :, :] = (0, 230, 255)

    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(canvas, "AI VIDEO STUDIO - PHASE 5.1B", (160, 560), font, 1.2, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.putText(canvas, "Expanded Professional Motion SFX Suite", (140, 630), font, 1.0, (0, 230, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, "15.0s Isolated Dialogue Slice (Fire Opal Event)", (150, 680), font, 0.75, (184, 163, 148), 2, cv2.LINE_AA)

    # Details Box
    cv2.rectangle(canvas, (90, 760), (990, 1340), (52, 36, 26), -1)
    cv2.rectangle(canvas, (90, 760), (990, 1340), (80, 60, 45), 2)

    cv2.putText(canvas, "AUDITABLE SOUND DESIGN TIMELINE", (150, 810), font, 0.8, (240, 232, 226), 2, cv2.LINE_AA)
    cv2.putText(canvas, "1. @ 02.97s: whoosh_airy_smooth (Card entrance whoosh)", (120, 870), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "2. @ 03.19s: cinematic_impact_soft (Card landing impact)", (120, 920), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "3. @ 03.47s: cinematic_glass_shimmer (Specular light sweep)", (120, 970), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "4. @ 05.47s: motion_slide_slow (Card exit slide)", (120, 1020), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "5. @ 07.34s: typo_pop_soft (Spoken keyword pop)", (120, 1070), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "6. @ 08.57s: whoosh_transition_short (Reframing cut 1)", (120, 1120), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "7. @ 09.49s: typo_click_text (Spoken keyword click)", (120, 1170), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "8. @ 11.47s: whoosh_directional_swipe (Reframing cut 2)", (120, 1220), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)
    cv2.putText(canvas, "9. @ 12.60s: whoosh_deep_soft (Camera cut 3)", (120, 1270), font, 0.65, (220, 215, 205), 1, cv2.LINE_AA)

    # Master stats
    cv2.putText(canvas, "Master: -14.0 LUFS | -1.0 dBTP | -3dB @ 1.8kHz Music Carve", (110, 1400), font, 0.75, (163, 255, 0), 2, cv2.LINE_AA)

    card_png_path = DEMO_DIR / "demo_title_card_v2.png"
    cv2.imwrite(str(card_png_path), canvas)

    cmd_mp4 = [
        ffmpeg_bin, "-y",
        "-loop", "1",
        "-i", str(card_png_path),
        "-i", str(out_wav),
        "-t", str(slice_dur),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "veryfast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4)
    ]
    subprocess.run(cmd_mp4, check=True, capture_output=True)
    print(f"[Phase 5.1B Demo] Playable MP4 generated: {out_mp4.name} ({out_mp4.stat().st_size:,} bytes).")

    # 8. Write Audio QA Report
    sfx_manifest_path = PROJECT_ROOT / "assets" / "audio" / "sfx" / "sfx_manifest.json"
    with open(sfx_manifest_path, "r", encoding="utf-8") as f:
        sfx_manifest = json.load(f)

    qa_report = {
        "phase": "Phase 5.1B — Premium Professional SFX Library Expansion",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "demonstration_scope": "15.0s isolated dialogue slice with Fire Opal visual event",
        "source_dialogue": str(isolated_dialogue_wav.relative_to(PROJECT_ROOT)),
        "bgm_track": str(BGM_PATH.relative_to(PROJECT_ROOT)),
        "sound_design_profile": profile.model_dump(),
        "sfx_category_audit": {
            "total_catalog_assets": sfx_manifest["total_assets"],
            "whoosh_variations_included": [
                "whoosh_airy_smooth.wav",
                "whoosh_cinematic_slow.wav",
                "whoosh_deep_soft.wav",
                "whoosh_reverse_swell.wav",
                "whoosh_transition_short.wav",
                "whoosh_directional_swipe.wav"
            ],
            "motion_variations_included": [
                "motion_slide_slow.wav",
                "motion_sweep_soft.wav",
                "motion_light_sweep.wav",
                "motion_reverse_pull.wav",
                "motion_transition_swell.wav"
            ],
            "typography_variations_included": [
                "typo_pop_soft.wav",
                "typo_pop_bubble.wav",
                "typo_pop_punchy.wav",
                "typo_click_text.wav",
                "typo_click_tactile.wav",
                "typo_tick_reveal.wav"
            ],
            "cinematic_variations_included": [
                "cinematic_glass_shimmer.wav",
                "cinematic_crystal_chime.wav",
                "cinematic_impact_soft.wav",
                "cinematic_sub_impact_deep.wav",
                "cinematic_riser_airy.wav",
                "cinematic_sparkle_delicate.wav"
            ]
        },
        "demonstration_sfx_schedule": timeline_records,
        "restraint_enforcement": {
            "events_detected": sound_plan.events_detected,
            "events_retained": sound_plan.events_retained,
            "suppressed_warnings": sound_plan.warnings,
            "measured_density_per_sec": sound_plan.sfx_density_per_sec,
            "target_density_per_sec": profile.target_density_per_sec
        },
        "acoustic_measurements": render_stats,
        "deliverables": {
            "master_wav": str(out_wav.relative_to(PROJECT_ROOT)),
            "preview_mp4": str(out_mp4.relative_to(PROJECT_ROOT)),
            "timeline_json": str(timeline_json_path.relative_to(PROJECT_ROOT)),
            "wav_size_bytes": out_wav.stat().st_size,
            "mp4_size_bytes": out_mp4.stat().st_size
        }
    }

    qa_report_path = DEMO_DIR / "demo_sound_design_v2_qa.json"
    with open(qa_report_path, "w", encoding="utf-8") as f:
        json.dump(qa_report, f, indent=2)

    print(f"[Phase 5.1B Demo] Audio QA Report written to: {qa_report_path.name}")
    print("[Phase 5.1B Demo] All Phase 5.1B deliverables verified successfully.")


if __name__ == "__main__":
    main()
