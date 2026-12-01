"""Load Gemini's labels into Label Studio as PREDICTIONS (drafts for a human to review).
Usage:  python scripts/upload_predictions.py [project_id]      (default: project 3)
Safe to run again: old Gemini predictions on the project are replaced, not doubled."""
import csv
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

PROJECT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 3
CSV_FILE = Path("exports/gemini_labels.csv")
MODEL = "gemini-3.5-flash-lite"
CHOICES = ["Person", "Car", "Food", "Animal", "Building"]  # must match project 3's choices

# 1. READ Gemini's answers: {"img_01.jpg": "Food", ...}
with CSV_FILE.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
cols = list(rows[0].keys())
label_col = next((c for c in cols if c.lower() in ("label", "gemini_label", "prediction", "class")), None)
if "image" not in cols or not label_col:
    sys.exit(f"STOP: expected columns 'image' and 'label' in {CSV_FILE}, found {cols}")
fix_case = {c.lower(): c for c in CHOICES}
gemini = {r["image"].strip(): fix_case.get(r[label_col].strip().lower()) for r in rows}
print(f"Read {len(gemini)} Gemini labels from {CSV_FILE}")

# 2. GET the project's tasks and match them to images by file name
s = get_session()
tasks = s.get(f"{BASE_URL}/api/tasks/", params={"project": PROJECT_ID, "page_size": 1000}, timeout=60).json()["tasks"]
print(f"Project {PROJECT_ID} has {len(tasks)} tasks")

# 3. REMOVE old Gemini predictions (so running twice doesn't make doubles)
removed = 0
for t in tasks:
    for p in s.get(f"{BASE_URL}/api/predictions/", params={"task": t["id"]}, timeout=30).json():
        if p.get("model_version") == MODEL:
            s.delete(f"{BASE_URL}/api/predictions/{p['id']}/", timeout=30).raise_for_status()
            removed += 1
if removed:
    print(f"Removed {removed} old Gemini predictions")

# 4. UPLOAD one prediction per task
added, skipped = 0, []
for t in tasks:
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]  # drop the random prefix
    label = gemini.get(image)
    if not label:
        skipped.append(image)
        continue
    r = s.post(f"{BASE_URL}/api/predictions/", json={
        "task": t["id"],
        "model_version": MODEL,
        "result": [{"from_name": "category", "to_name": "image", "type": "choices",
                    "value": {"choices": [label]}}],
    }, timeout=30)
    r.raise_for_status()
    added += 1

# 5. TELL the project to show these drafts to the annotator
s.patch(f"{BASE_URL}/api/projects/{PROJECT_ID}/",
        json={"show_collab_predictions": True, "model_version": MODEL}, timeout=30).raise_for_status()

print(f"Predictions added: {added}")
if skipped:
    print(f"Skipped (no Gemini label or unknown label): {skipped}")
print(f"Open it: {BASE_URL}/projects/{PROJECT_ID}/")