import json
from pathlib import Path
import sys

PROJECT_ROOT = Path("D:/Documents/AI-Video-Studio")
sys.path.insert(0, str(PROJECT_ROOT))

from core.exporters.fcp7_xml_builder import build_fcp7_xml, export_fcp7_xml
from core.timeline.models import EditPlan, MediaReference, AudioTrackPlan, OverlayPlan

JOB_DIR = PROJECT_ROOT / "jobs" / "rough-cut-test-02"
plan_path = JOB_DIR / "edit_plan_v4.json"
out_xml_path = JOB_DIR / "test_premiere_sequence.xml"

with open(plan_path, "r", encoding="utf-8") as f:
    plan = EditPlan.model_validate_json(f.read())

print("Loaded base edit plan with", len(plan.clips), "clips.")
result = export_fcp7_xml(plan, out_xml_path)
print(f"Exported FCP7 XML: {out_xml_path.name} ({out_xml_path.stat().st_size} bytes)")
print(f"Video clips: {result.video_clip_count}, Audio clips: {result.audio_clip_count}")
print(f"Warnings ({len(result.warnings)}): {[w.message for w in result.warnings]}")
