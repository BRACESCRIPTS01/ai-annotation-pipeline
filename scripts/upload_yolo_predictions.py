"""Make a new project with the pool images, pre-labelled by YOUR YOLO model, with confidence scores.
Prints the ACTIVE LEARNING review order: least confident images first.
Usage:  python scripts/upload_yolo_predictions.py"""
import json
import re
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

SOURCE_PROJECT = 4  # copy the labeling setup from your best box project
TITLE = "Pool - YOLO pre-labels"
MODEL = "yolo26n-lesson9"
DRAFT_CONF = 0.25  # boxes below this confidence are not shown as drafts
MIN_AREA = 0.005   # same min box size rule as Lesson 8
preds = json.loads(Path("exports/yolo_preds.json").read_text(encoding="utf-8"))

s = get_session()
for p in s.get(f"{BASE_URL}/api/projects/", params={"page_size": 100}, timeout=30).json()["results"]:
    if p["title"] == TITLE:
        sys.exit(f"STOP: project '{TITLE}' already exists (id {p['id']}). Nothing changed.")

config = s.get(f"{BASE_URL}/api/projects/{SOURCE_PROJECT}/", timeout=30).json()["label_config"]
from_name = re.search(r'<RectangleLabels[^>]*name="([^"]+)"', config).group(1)
to_name = re.search(r'<RectangleLabels[^>]*toName="([^"]+)"', config).group(1)
r = s.post(f"{BASE_URL}/api/projects/", json={
    "title": TITLE, "label_config": config, "show_collab_predictions": True, "model_version": MODEL,
}, timeout=30)
r.raise_for_status()
pid = r.json()["id"]
print(f"Created project {pid}: {TITLE}")

paths = sorted(Path("data/pool").glob("*.jpg"))
files = [(p.name, (p.name, p.open("rb"), "image/jpeg")) for p in paths]
r = s.post(f"{BASE_URL}/api/projects/{pid}/import", files=files, timeout=120)
for _, (_, f, _) in files:
    f.close()
r.raise_for_status()
print(f"Images uploaded: {r.json().get('task_count')}")

queue = []
tasks = s.get(f"{BASE_URL}/api/tasks/", params={"project": pid, "page_size": 1000}, timeout=60).json()["tasks"]
for t in tasks:
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
    result = []
    for b in preds.get(image, []):
        if b["conf"] < DRAFT_CONF or b["width"] * b["height"] / 10000 < MIN_AREA:
            continue
        result.append({"from_name": from_name, "to_name": to_name, "type": "rectanglelabels",
                       "score": b["conf"],
                       "value": {"x": b["x"], "y": b["y"], "width": b["width"], "height": b["height"],
                                 "rotation": 0, "rectanglelabels": [b["label"]]}})
    # Image score = its LEAST confident box. No boxes = 1.0 (but see the warning below!)
    score = min((b["score"] for b in result), default=1.0)
    s.post(f"{BASE_URL}/api/predictions/", json={"task": t["id"], "model_version": MODEL,
                                                 "score": score, "result": result}, timeout=30).raise_for_status()
    queue.append((score, image, len(result)))

print(f"\nACTIVE LEARNING QUEUE - review in this order (least sure first):")
for i, (score, image, n) in enumerate(sorted(queue), 1):
    note = "  <- EMPTY: the model saw nothing. Check for missed objects!" if n == 0 else ""
    print(f"  {i:2}. {image}  score {score:.2f}  ({n} box(es)){note}")
print(f"\nOpen it: {BASE_URL}/projects/{pid}/")