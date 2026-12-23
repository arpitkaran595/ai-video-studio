import json
from pathlib import Path
import sys

PROJECT_ROOT = Path("D:/Documents/AI-Video-Studio")
sys.path.insert(0, str(PROJECT_ROOT))

from core.timeline.audio_designer import (
    AudioDesigner,
    SoundDesignProfile,
    SFXEventType,
)
from core.timeline.models import EditPlan

plan_path = PROJECT_ROOT / "jobs" / "rough-cut-test-02" / "edit_plan_v4.json"
with open(plan_path, "r", encoding="utf-8") as f:
    plan = EditPlan.model_validate_json(f.read())

designer = AudioDesigner()
profile = designer.load_profile("podcast_high_retention_sfx")

# Define our 4 visual events with exact timestamps
visual_events = [
    {
        "id": "event_01_fire_opal",
        "title": "MEXICAN FIRE OPAL",
        "t_in": 15.05,
        "t_out": 17.20,
    },
    {
        "id": "event_02_tarot_store",
        "title": "TAROT LIFE STORE",
        "t_in": 20.20,
        "t_out": 22.45,
    },
    {
        "id": "event_03_date_night",
        "title": "DATE NIGHT",
        "t_in": 30.60,
        "t_out": 33.10,
    },
    {
        "id": "event_04_chromatic_shift",
        "title": "ORANGE TO GREEN",
        "t_in": 36.80,
        "t_out": 39.40,
    },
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

print(f"SFX Plan generated:")
print(f"Profile: {sfx_plan.profile_id} ({sfx_plan.mode})")
print(f"Events detected: {sfx_plan.events_detected}, retained: {sfx_plan.events_retained}")
print(f"Density: {sfx_plan.sfx_density_per_sec:.2f} SFX/sec")
print("\nScheduled SFX items:")
for s in sfx_plan.selected_sfx:
    print(f"[{s.timeline_start:6.2f}s] {s.event_type.value:22s} -> {s.sfx_file:30s} (gain: {s.gain_db:5.1f}dB) | {s.trigger_reason}")
