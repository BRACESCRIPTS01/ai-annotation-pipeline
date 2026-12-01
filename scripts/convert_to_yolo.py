import json
from pathlib import Path

# ---------- PART 1: CONVERT Label Studio JSON -> YOLO ----------
CLASSES = ["Person", "Car", "Animal"]  # OUR order (same as the schema)
MINE = Path("exports/yolo_mine")
(MINE / "labels").mkdir(parents=True, exist_ok=True)
(MINE / "classes.txt").write_text("\n".join(CLASSES) + "\n")

with open("exports/boxes_v2.json", encoding="utf-8") as f:
    tasks = json.load(f)

for t in tasks:
    image = t["file_upload"].split("-", 1)[1]  # remove random prefix
    lines = []
    for r in t["annotations"][0]["result"]:
        if r["type"] != "rectanglelabels":
            continue
        v = r["value"]
        # Label Studio: top-left corner, 0-100 percent -> YOLO: centre, 0-1
        xc = (v["x"] + v["width"] / 2) / 100
        yc = (v["y"] + v["height"] / 2) / 100
        w = v["width"] / 100
        h = v["height"] / 100
        class_id = CLASSES.index(v["rectanglelabels"][0])
        lines.append(f"{class_id} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")
    (MINE / "labels" / image.replace(".jpg", ".txt")).write_text("\n".join(lines) + "\n")

print(f"Converted {len(tasks)} images -> {MINE}")

# ---------- PART 2: COMPARE with Label Studio's YOLO export ----------
def read_boxes(folder, image_stem):
    classes = (folder / "classes.txt").read_text().split()
    file = next((folder / "labels").glob(f"*{image_stem}.txt"))
    boxes = []
    for line in file.read_text().splitlines():
        if line.strip():
            class_id, *nums = line.split()
            boxes.append((classes[int(class_id)], *map(float, nums)))  # number -> NAME
    return sorted(boxes)

def same(a, b):
    return len(a) == len(b) and all(
        x[0] == y[0] and all(abs(p - q) < 0.0001 for p, q in zip(x[1:], y[1:]))
        for x, y in zip(a, b)
    )

LS = Path("exports/yolo_labelstudio")
stems = sorted(f.stem for f in (MINE / "labels").glob("*.txt"))
bad = [s for s in stems if not same(read_boxes(MINE, s), read_boxes(LS, s))]
print(f"Compared {len(stems)} images by class NAME: {len(stems) - len(bad)} match, {len(bad)} mismatch")
for s in bad:
    print("  MISMATCH:", s)
print("\nimg_14 in YOUR file (Person=0, Car=1, Animal=2):")
print((MINE / "labels" / "img_14.txt").read_text())