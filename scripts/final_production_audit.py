"""
scripts/final_production_audit.py — Comprehensive Audit for Final Production Delivery
Inspects all media assets, video composites, audio stems, SFX library, music, fonts, and exporters.
"""

import json
from pathlib import Path
import subprocess

PROJECT_ROOT = Path("D:/Documents/AI-Video-Studio")
JOB_DIR = PROJECT_ROOT / "jobs" / "rough-cut-test-02"

print("=" * 70)
print("FINAL PRODUCTION AUDIT — AI VIDEO STUDIO")
print("=" * 70)

# 1. Base composite video check
base_video = JOB_DIR / "temp_base_v10_cinematic.mp4"
print(f"\n1. Base Composite Video: {base_video.name}")
if base_video.exists():
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate",
        "-of", "json", str(base_video)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    probe_data = json.loads(res.stdout)
    fmt = probe_data.get("format", {})
    streams = probe_data.get("streams", [])
    print(f"   Size: {float(fmt.get('size', 0)) / (1024*1024):.2f} MB")
    print(f"   Duration: {float(fmt.get('duration', 0)):.3f}s")
    for s in streams:
        if s.get("codec_type") == "video":
            print(f"   Video Stream: {s.get('codec_name')} {s.get('width')}x{s.get('height')} @ {s.get('r_frame_rate')} fps")
        elif s.get("codec_type") == "audio":
            print(f"   Audio Stream: {s.get('codec_name')}")
else:
    print("   ERROR: Base video not found!")

# 2. Check audio assets: music and sfx
music_dir = PROJECT_ROOT / "assets" / "audio" / "music"
sfx_dir = PROJECT_ROOT / "assets" / "audio" / "sfx"
print(f"\n2. Audio Assets:")
music_files = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
print(f"   Music tracks ({len(music_files)}): {[f.name for f in music_files]}")
sfx_files = list(sfx_dir.glob("*.wav")) + list(sfx_dir.glob("*.mp3"))
print(f"   SFX assets count: {len(sfx_files)}")

# 3. Check fonts
fonts_dir = PROJECT_ROOT / "assets" / "fonts"
fonts = list(fonts_dir.glob("*.ttf")) + list(fonts_dir.glob("*.otf"))
print(f"\n3. Fonts ({len(fonts)}): {[f.name for f in fonts]}")

# 4. Check edit plan
edit_plan_path = JOB_DIR / "edit_plan_v4.json"
print(f"\n4. Edit Plan: {edit_plan_path.name}")
if edit_plan_path.exists():
    with open(edit_plan_path, "r", encoding="utf-8") as f:
        plan = json.load(f)
    print(f"   Captions: {len(plan.get('captions', []))}")
    print(f"   Clips: {len(plan.get('clips', []))}")
    print(f"   Visual events: {len(plan.get('visual_events', []))}")

# 5. Check existing audio designer output or capabilities
print("\n5. Checking core modules...")
try:
    from core.timeline.audio_designer import AudioDesigner, AudioDesignerPlan
    print("   core.timeline.audio_designer: AVAILABLE")
except Exception as e:
    print(f"   core.timeline.audio_designer: ERROR ({e})")

try:
    from core.export.fcp7_xml import export_fcp7_xml
    print("   core.export.fcp7_xml: AVAILABLE")
except Exception as e:
    print(f"   core.export.fcp7_xml: ERROR ({e})")

print("\nAudit completed.")
