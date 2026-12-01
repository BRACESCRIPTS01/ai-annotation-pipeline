"""Compare Gemini's boxes with YOUR boxes (project 2) using IoU.
Usage:  python scripts/compare_boxes.py [project_id]      (default: project 2)"""
import csv
import json
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

PROJECT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 2
GEMINI_FILE = Path("exports/gemini_boxes.json")
OUT = Path("exports/box_compare.csv")
MATCH_IOU = 0.5   # overlap needed to count as "the same object"
MIN_AREA = 0.005  # MIN BOX SIZE RULE: drop AI boxes smaller than 0.5% of the image


def iou(a, b):
    """a, b = (x1, y1, x2, y2) as fractions 0-1. Overlap area / combined area."""
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0


# 1. YOUR boxes, straight from Label Studio (always fresh)
s = get_session()
tasks = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}/export", params={"exportType": "JSON"}, timeout=120).json()
human = {}
for t in tasks:
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
    anns = [a for a in t["annotations"] if not a.get("was_cancelled")]
    human[image] = []
    for r in (anns[-1]["result"] if anns else []):
        if r["type"] == "rectanglelabels":
            v = r["value"]
            x, y, w, h = v["x"] / 100, v["y"] / 100, v["width"] / 100, v["height"] / 100
            human[image].append((v["rectanglelabels"][0], (x, y, x + w, y + h)))

# 2. GEMINI's boxes: [ymin, xmin, ymax, xmax] on a 0-1000 scale -> (x1, y1, x2, y2) fractions
gemini_raw = json.loads(GEMINI_FILE.read_text(encoding="utf-8"))
gemini, dropped = {}, []
for image, boxes in gemini_raw.items():
    gemini[image] = []
    for b in boxes:
        if len(b.get("box_2d", [])) != 4:
            print(f"  {image}: skipped a broken Gemini box {b}")
            continue
        ymin, xmin, ymax, xmax = [v / 1000 for v in b["box_2d"]]
        box = (b["label"], (xmin, ymin, xmax, ymax))
        if (xmax - xmin) * (ymax - ymin) < MIN_AREA:
            dropped.append((image, box))
        else:
            gemini[image].append(box)

# 3. MATCH: best-overlapping pairs first, each box used once
rows, ious = [], []
for image in sorted(set(human) | set(gemini)):
    H, G = human.get(image, []), gemini.get(image, [])
    pairs = sorted(((iou(h[1], g[1]), i, j) for i, h in enumerate(H) for j, g in enumerate(G)), reverse=True)
    used_h, used_g = set(), set()
    for score, i, j in pairs:
        if score < MATCH_IOU or i in used_h or j in used_g:
            continue
        used_h.add(i); used_g.add(j); ious.append(score)
        rows.append([image, "MATCH", H[i][0], G[j][0], round(score, 2)])
    rows += [[image, "MISSED by Gemini", H[i][0], "", ""] for i in range(len(H)) if i not in used_h]
    rows += [[image, "EXTRA from Gemini", "", G[j][0], ""] for j in range(len(G)) if j not in used_g]

with OUT.open("w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([["image", "result", "your_label", "gemini_label", "iou"]] + rows)

# 4. REPORT
matches = [r for r in rows if r[1] == "MATCH"]
n_h = sum(len(v) for v in human.values())
n_g = sum(len(v) for v in gemini.values())
same_label = sum(r[2] == r[3] for r in matches)
print(f"\nBOX REPORT - your project {PROJECT_ID} vs Gemini")
print(f"  Your boxes: {n_h}   Gemini boxes: {n_g + len(dropped)}  ({len(dropped)} dropped by min-size rule {MIN_AREA:.1%})")
print(f"  Matched (IoU >= {MATCH_IOU}): {len(matches)}   average IoU: {sum(ious) / max(len(ious), 1):.2f}")
print(f"  Same label on matched boxes: {same_label}/{len(matches)}")
print(f"  Missed by Gemini: {n_h - len(matches)}   Extra from Gemini: {n_g - len(matches)}")
print(f"  Recall (your boxes Gemini found):  {len(matches) / max(n_h, 1):.0%}")
print(f"  Precision (Gemini boxes that were right): {len(matches) / max(n_g, 1):.0%}")
print("\n  Per image (you / Gemini / matched):")
for image in sorted(human):
    m = sum(1 for r in matches if r[0] == image)
    flag = "" if len(human[image]) == len(gemini.get(image, [])) == m else "  <- check"
    print(f"    {image}: {len(human[image])} / {len(gemini.get(image, []))} / {m}{flag}")
for r in matches:
    if r[2] != r[3]:
        print(f"  LABEL DIFFERS {r[0]}: you {r[2]}, Gemini {r[3]} (IoU {r[4]})")
print(f"\nSaved: {OUT}")