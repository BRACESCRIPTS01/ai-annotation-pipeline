"""Build a YOLO training pack from a Label Studio box project (default: project 4, your best boxes).
Output: exports/yolo_pack.zip  ->  upload this ONE file to Colab.
Inside: data.yaml, images/train|val, labels/train|val, pool/ (unlabelled images for the model to label)
Usage:  python scripts/make_yolo_pack.py [project_id]"""
import re
import shutil
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

PROJECT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 4
PACK = Path("exports/yolo_pack")
VAL_EVERY = 4  # every 4th image goes to "val" (the model never trains on these - used to grade it)

s = get_session()
config = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}/", timeout=30).json()["label_config"]
classes = re.findall(r'<Label[^>]*value="([^"]+)"', config)
tasks = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}/export", params={"exportType": "JSON"}, timeout=120).json()

if PACK.exists():
    shutil.rmtree(PACK)  # start clean every time (idempotent)
for part in ("train", "val"):
    (PACK / "images" / part).mkdir(parents=True)
    (PACK / "labels" / part).mkdir(parents=True)

counts = {"train": 0, "val": 0}
boxes_total = 0
for n, t in enumerate(sorted(tasks, key=lambda t: t["data"]["image"].split("-", 1)[-1])):
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
    anns = [a for a in t["annotations"] if not a.get("was_cancelled")]
    if not anns:
        print(f"  {image}: no annotation - skipped")
        continue
    part = "val" if n % VAL_EVERY == VAL_EVERY - 1 else "train"
    src = Path("data/boxes") / image
    if not src.exists():
        sys.exit(f"STOP: {src} not found")
    shutil.copy(src, PACK / "images" / part / image)
    lines = []
    for r in anns[-1]["result"]:
        if r["type"] != "rectanglelabels":
            continue
        v = r["value"]
        xc, yc = (v["x"] + v["width"] / 2) / 100, (v["y"] + v["height"] / 2) / 100
        lines.append(f"{classes.index(v['rectanglelabels'][0])} {xc:.6f} {yc:.6f} {v['width'] / 100:.6f} {v['height'] / 100:.6f}")
    (PACK / "labels" / part / (Path(image).stem + ".txt")).write_text("\n".join(lines) + "\n")
    counts[part] += 1
    boxes_total += len(lines)

# The unlabelled pool, for the model to label after training
shutil.copytree("data/pool", PACK / "pool", ignore=shutil.ignore_patterns("*.txt"))

(PACK / "data.yaml").write_text(
    "path: /content/yolo_pack\ntrain: images/train\nval: images/val\nnames:\n"
    + "".join(f"  {i}: {c}\n" for i, c in enumerate(classes))
)

zip_path = shutil.make_archive(str(PACK), "zip", PACK)
print(f"Classes: {classes}")
print(f"Train images: {counts['train']}   Val images: {counts['val']}   Boxes: {boxes_total}")
print(f"Pool images: {len(list((PACK / 'pool').glob('*.jpg')))}")
print(f"Saved: {zip_path}  ({Path(zip_path).stat().st_size / 1e6:.1f} MB)")