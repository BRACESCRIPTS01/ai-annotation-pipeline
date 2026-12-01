"""Make a NEW project with the 12 box images, already pre-labelled with Gemini's boxes.
Same labeling setup as project 2. Tiny boxes are removed first (min box size rule).
Usage:  python scripts/prelabel_boxes.py"""
import json
import re
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

SOURCE_PROJECT = 2  # copy the labeling setup from your box project
TITLE = "Boxes - Gemini pre-labels"
MODEL = "gemini-3.5-flash-lite"
MIN_AREA = 0.005  # same min box size rule as compare_boxes.py
gemini = json.loads(Path("exports/gemini_boxes.json").read_text(encoding="utf-8"))

s = get_session()

# 1. Don't make doubles: stop if the project already exists
for p in s.get(f"{BASE_URL}/api/projects/", params={"page_size": 100}, timeout=30).json()["results"]:
    if p["title"] == TITLE:
        sys.exit(f"STOP: project '{TITLE}' already exists (id {p['id']}). Nothing changed.")

# 2. CREATE the project with the same labeling setup as project 2
config = s.get(f"{BASE_URL}/api/projects/{SOURCE_PROJECT}/", timeout=30).json()["label_config"]
from_name = re.search(r'<RectangleLabels[^>]*name="([^"]+)"', config).group(1)
to_name = re.search(r'<RectangleLabels[^>]*toName="([^"]+)"', config).group(1)
r = s.post(f"{BASE_URL}/api/projects/", json={
    "title": TITLE, "label_config": config,
    "show_collab_predictions": True, "model_version": MODEL,
}, timeout=30)
r.raise_for_status()
pid = r.json()["id"]
print(f"Created project {pid}: {TITLE}")

# 3. UPLOAD the 12 images
paths = sorted(Path("data/boxes").glob("*.jpg"))
files = [(p.name, (p.name, p.open("rb"), "image/jpeg")) for p in paths]  # unique field name per file
r = s.post(f"{BASE_URL}/api/projects/{pid}/import", files=files, timeout=120)
for _, (_, f, _) in files:
    f.close()
r.raise_for_status()
print(f"Images uploaded: {r.json().get('task_count')}")

# 4. ADD Gemini's boxes as predictions (drafts)
added = dropped = 0
tasks = s.get(f"{BASE_URL}/api/tasks/", params={"project": pid, "page_size": 1000}, timeout=60).json()["tasks"]
for t in tasks:
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
    result = []
    for b in gemini.get(image, []):
        if len(b.get("box_2d", [])) != 4:
            continue
        ymin, xmin, ymax, xmax = [v / 10 for v in b["box_2d"]]  # 0-1000 -> 0-100 (%)
        if (xmax - xmin) * (ymax - ymin) / 10000 < MIN_AREA:
            dropped += 1
            continue
        result.append({"from_name": from_name, "to_name": to_name, "type": "rectanglelabels",
                       "value": {"x": xmin, "y": ymin, "width": xmax - xmin, "height": ymax - ymin,
                                 "rotation": 0, "rectanglelabels": [b["label"]]}})
    s.post(f"{BASE_URL}/api/predictions/", json={"task": t["id"], "model_version": MODEL, "result": result},
           timeout=30).raise_for_status()
    added += len(result)

print(f"Gemini boxes added as drafts: {added}  (tiny boxes dropped: {dropped})")
print(f"Open it: {BASE_URL}/projects/{pid}/")