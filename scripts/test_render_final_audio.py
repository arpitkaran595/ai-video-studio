import json
from pathlib import Path
import sys

PROJECT_ROOT = Path("D:/Documents/AI-Video-Studio")
sys.path.insert(0, str(PROJECT_ROOT))

from core.timeline.audio_designer import (
    AudioDesigner,
    SoundDesignProfile,
)
from core.timeline.models import EditPlan

JOB_DIR = PROJECT_ROOT / "jobs" / "rough-cut-test-02"
plan_path = JOB_DIR / "edit_plan_v4.json"
dialogue_path = JOB_DIR / "clean_dialogue_track.wav"
bgm_path = PROJECT_ROOT / "assets" / "audio" / "Chill_Wave_Kevin_MacLeod.mp3"
out_audio_path = JOB_DIR / "final_mastered_audio.wav"

with open(plan_path, "r", encoding="utf-8") as f:
    plan = EditPlan.model_validate_json(f.read())

designer = AudioDesigner()
profile = designer.load_profile("podcast_high_retention_sfx")

visual_events = [
    {"id": "event_01_fire_opal", "title": "MEXICAN FIRE OPAL", "t_in": 15.05, "t_out": 17.20},
    {"id": "event_02_tarot_store", "title": "TAROT LIFE STORE", "t_in": 20.20, "t_out": 22.45},
    {"id": "event_03_date_night", "title": "DATE NIGHT", "t_in": 30.60, "t_out": 33.10},
    {"id": "event_04_chromatic_shift", "title": "ORANGE TO GREEN", "t_in": 36.80, "t_out": 39.40},
]

emphasized_words = [
    "boyfriend", "fighting", "flat", "takeout", "10", "roommate", "mia",
    "crystals", "fire", "opal", "venus", "passion", "laughed", "tarot",
    "ring", "cards", "three", "magic", "date", "friday", "laughing",
    "talking", "shifts", "green", "ridiculous", "try"
]

sfx_plan = designer.synthesize_sound_design_timeline(
    edit_plan=plan,
    profile=profile,
    visual_events=visual_events,
    emphasized_words=emphasized_words,
)

print(f"Synthesized SFX plan: {len(sfx_plan.selected_sfx)} events retained.")
print("Rendering multi-stem mix...")
res = designer.render_mix(
    dialogue_path=dialogue_path,
    output_path=out_audio_path,
    sfx_plan=sfx_plan,
    bgm_path=bgm_path,
    profile=profile,
)

print("Render successful!")
print(f"File size: {res['file_size_bytes']} bytes")
print(f"Duration: {res['duration_seconds']:.3f}s")
print(f"Measured Integrated Loudness: {res['measured_integrated_lufs']} LUFS (Target: {res['target_lufs']} LUFS)")
print(f"Measured True Peak: {res['measured_true_peak_dbtp']} dBFS (Target: {res['target_true_peak_dbtp']} dBTP)")
print(f"Measured Loudness Range: {res['measured_loudness_range_lu']} LU")
