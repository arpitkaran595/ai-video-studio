"""
Phase 5.1 Isolated Sound Design Demonstration Script
AI Video Studio — Phase 5.1

Demonstrates the procedural sound design engine on a 15-second isolated slice
of rough-cut-test-02 containing dialogue, cuts, keyword emphasis, and a visual event.

Mixes 3 active stems:
1. A1: Dialogue (Voice priority)
2. A2: Procedural SFX (Transitions, reveals, pops, accents)
3. A3: Ducked BGM (Chill Wave with 1.8kHz formant carve and sidechain compression)

Outputs:
- jobs/rough-cut-test-02/phase_5_1_demo/demo_sound_design_mix.wav
- jobs/rough-cut-test-02/phase_5_1_demo/demo_sound_design_mix.mp4 (playable audio + visual title card)
- jobs/rough-cut-test-02/phase_5_1_demo/demo_sound_design_qa.json
"""

import json
from pathlib import Path
import subprocess
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.analyzer.probing import probe_media
from core.analyzer.proxy_generator import get_ffmpeg_executable
from core.timeline.audio_designer import AudioDesigner
from core.timeline.manifest import load_edit_plan_manifest
from core.timeline.models import ClipPlan, EditPlan

PROJECT_ROOT = Path(__file__).resolve().parent.parent
JOB_DIR = PROJECT_ROOT / "jobs" / "rough-cut-test-02"
DEMO_DIR = JOB_DIR / "phase_5_1_demo"
RAW_VIDEO = PROJECT_ROOT / "media" / "test_inputs" / "rough_cut_test.mp4"
BGM_PATH = PROJECT_ROOT / "assets" / "audio" / "Chill_Wave_Kevin_MacLeod.mp3"


def main():
    print(f"[Phase 5.1 Demo] Initializing isolated audio demonstration in: {DEMO_DIR}")
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_bin = get_ffmpeg_executable()

    # 1. Load active edit plan
    edit_plan_path = JOB_DIR / "edit_plan_v4.json"
    if not edit_plan_path.exists():
        edit_plan_path = JOB_DIR / "edit_plan.json"

    full_plan = load_edit_plan_manifest(edit_plan_path)

    # 2. Extract a 15.0s isolated dialogue slice
    slice_dur = 15.0
    isolated_dialogue_wav = DEMO_DIR / "dialogue_isolated_15s.wav"

    print(f"[Phase 5.1 Demo] Extracting {slice_dur:.1f}s isolated dialogue slice from: {RAW_VIDEO.name}...")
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

    # Adjust last clip if exceeds slice_dur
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
        plan_id="plan_phase_5_1_demo_15s",
        settings=full_plan.settings,
        media_references=full_plan.media_references,
        clips=adjusted_clips,
        audio_tracks=[],
        captions=demo_captions
    )

    # Visual event occurring in this 15s window (Fire Opal card entrance at 3.0s)
    demo_visual_events = [
        {
            "id": "event_1_fire_opal",
            "title": "Mexican Fire Opal",
            "t_in": 3.0,
            "t_out": 5.5
        }
    ]

    # 4. Run AudioDesigner in Mode 1 (Premium High-Retention)
    designer = AudioDesigner()
    profile = designer.load_profile("podcast_high_retention_sfx")

    print("[Phase 5.1 Demo] Analyzing dialogue, cuts, keywords, and Fire Opal card reveal...")
    t0 = time.perf_counter()
    sound_plan = designer.synthesize_sound_design_timeline(
        edit_plan=demo_plan,
        profile=profile,
        visual_events=demo_visual_events,
        emphasized_words=["total", "same", "flat"]
    )
    analysis_time = time.perf_counter() - t0

    print(f"[Phase 5.1 Demo] Analysis complete in {analysis_time*1000:.1f}ms:")
    print(f"  - Detected candidate events: {sound_plan.events_detected}")
    print(f"  - Retained after restraint:  {sound_plan.events_retained}")
    print(f"  - Resulting SFX density:     {sound_plan.sfx_density_per_sec:.2f} SFX/sec")
    for sfx in sound_plan.selected_sfx:
        print(f"    * @ {sfx.timeline_start:05.2f}s | {sfx.event_type.value:18s} | {sfx.sfx_file:26s} | {sfx.gain_db:+.1f} dB | {sfx.trigger_reason}")

    # 5. Render multi-stem audio mix (Dialogue + SFX + Ducked BGM)
    out_wav = DEMO_DIR / "demo_sound_design_mix.wav"
    out_mp4 = DEMO_DIR / "demo_sound_design_mix.mp4"

    print(f"[Phase 5.1 Demo] Rendering 3-stem audio mix to '{out_wav.name}'...")
    render_stats = designer.render_mix(
        dialogue_path=isolated_dialogue_wav,
        output_path=out_wav,
        sfx_plan=sound_plan,
        bgm_path=BGM_PATH,
        profile=profile
    )
    print(f"[Phase 5.1 Demo] Render complete:")
    print(f"  - Integrated Loudness:  {render_stats['measured_integrated_lufs']} LUFS (Target: {profile.master_lufs} LUFS)")
    print(f"  - Maximum True Peak:    {render_stats['measured_true_peak_dbtp']} dBTP (Target: <= {profile.true_peak_dbtp} dBTP)")
    print(f"  - Loudness Range (LRA): {render_stats['measured_loudness_range_lu']} LU")

    # 6. Render MP4 demonstration wrapper with title card for playback
    print(f"[Phase 5.1 Demo] Rendering playable demonstration MP4 to '{out_mp4.name}'...")
    import cv2
    import numpy as np

    # Create 1080x1920 dark slate canvas (BGR: 42, 23, 15)
    canvas = np.full((1920, 1080, 3), (42, 23, 15), dtype=np.uint8)

    # Accent top border (Yellow BGR: 0, 230, 255)
    canvas[0:10, :, :] = (0, 230, 255)

    # Text blocks
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(canvas, "AI VIDEO STUDIO - PHASE 5.1", (180, 620), font, 1.2, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.putText(canvas, "Procedural Sound Design Demonstration", (160, 700), font, 1.0, (0, 230, 255), 2, cv2.LINE_AA)
    cv2.putText(canvas, "15.0s Isolated Dialogue Slice with Fire Opal Event", (140, 750), font, 0.8, (184, 163, 148), 2, cv2.LINE_AA)

    # Stem Breakdown container
    cv2.rectangle(canvas, (100, 840), (980, 1220), (59, 41, 30), -1)
    cv2.rectangle(canvas, (100, 840), (980, 1220), (85, 65, 51), 2)

    cv2.putText(canvas, "FOUR-TIER ACOUSTIC STEM ARCHITECTURE", (160, 890), font, 0.8, (240, 232, 226), 2, cv2.LINE_AA)
    cv2.putText(canvas, "* Stem 1 (A1): Dialogue Master (Voice Priority)", (130, 950), font, 0.7, (225, 213, 203), 2, cv2.LINE_AA)
    cv2.putText(canvas, "* Stem 2 (A2): Procedural SFX (Whoosh, Pop, Impact, Chime)", (130, 1010), font, 0.7, (225, 213, 203), 2, cv2.LINE_AA)
    cv2.putText(canvas, "* Stem 3 (A3): Ducked BGM + 1.8 kHz Formant Notch (-3 dB)", (130, 1070), font, 0.7, (225, 213, 203), 2, cv2.LINE_AA)
    cv2.putText(canvas, "* Master Target: -14.0 LUFS | -1.0 dBTP True Peak", (130, 1140), font, 0.75, (163, 255, 0), 2, cv2.LINE_AA)

    card_png_path = DEMO_DIR / "demo_title_card.png"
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
    print(f"[Phase 5.1 Demo] Playable MP4 generated: {out_mp4} ({out_mp4.stat().st_size:,} bytes).")

    # 7. Write QA Report JSON
    qa_report = {
        "phase": "Phase 5.1 — Procedural Sound Design Engine",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "demonstration_scope": "15.0s isolated dialogue slice with Fire Opal visual event",
        "source_dialogue": str(isolated_dialogue_wav.relative_to(PROJECT_ROOT)),
        "bgm_track": str(BGM_PATH.relative_to(PROJECT_ROOT)),
        "sound_design_profile": profile.model_dump(),
        "sfx_editorial_manifest": [s.model_dump() for s in sound_plan.selected_sfx],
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
            "wav_size_bytes": out_wav.stat().st_size,
            "mp4_size_bytes": out_mp4.stat().st_size
        }
    }

    qa_report_path = DEMO_DIR / "demo_sound_design_qa.json"
    with open(qa_report_path, "w", encoding="utf-8") as f:
        json.dump(qa_report, f, indent=2)

    print(f"[Phase 5.1 Demo] QA Report written to: {qa_report_path.name}")
    print("[Phase 5.1 Demo] Verification completed successfully.")


if __name__ == "__main__":
    main()
