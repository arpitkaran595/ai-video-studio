import json
from pathlib import Path

plan_path = Path("jobs/rough-cut-test-02/edit_plan_v4.json")
with open(plan_path, "r", encoding="utf-8") as f:
    plan = json.load(f)

print(f"Total captions: {len(plan['captions'])}")
total_words = 0
for c in plan['captions']:
    words = c.get('words', [])
    total_words += len(words)
    print(f"[{c['id']}] ({c['timeline_start']:.2f}s - {c['timeline_end']:.2f}s): {c['text']}")

print(f"\nTotal words: {total_words}")
