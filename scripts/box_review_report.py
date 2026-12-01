"""What did the reviewer do with Gemini's box drafts, and how much time did it save?
Usage:  python scripts/box_review_report.py [review_project] [original_project]   (default: 4 2)"""
import csv
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

REVIEW = int(sys.argv[1]) if len(sys.argv) > 1 else 4    # Gemini drafts, reviewed by you
ORIGINAL = int(sys.argv[2]) if len(sys.argv) > 2 else 2  # drawn by you from scratch (Lesson 4)
MODEL = "gemini-3.5-flash-lite"
OUT = Path(f"exports/box_review_project{REVIEW}.csv")


def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0


def boxes(result):
    out = []
    for r in result:
        if r["type"] == "rectanglelabels":
            v = r["value"]
            x, y = v["x"] / 100, v["y"] / 100
            out.append((v["rectanglelabels"][0], (x, y, x + v["width"] / 100, y + v["height"] / 100)))
    return out


def match(A, B, need=0.5):
    """Pair boxes from A and B, best overlap first. Returns [(i, j, iou)]."""
    pairs = sorted(((iou(a[1], b[1]), i, j) for i, a in enumerate(A) for j, b in enumerate(B)), reverse=True)
    used_a, used_b, out = set(), set(), []
    for score, i, j in pairs:
        if score >= need and i not in used_a and j not in used_b:
            used_a.add(i); used_b.add(j); out.append((i, j, score))
    return out


def load(project):
    """{image: (final boxes, seconds, task id)} from the latest annotation of each task."""
    data = {}
    for t in s.get(f"{BASE_URL}/api/projects/{project}/export", params={"exportType": "JSON"}, timeout=120).json():
        image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
        anns = [a for a in t["annotations"] if not a.get("was_cancelled")]
        if anns:
            data[image] = (boxes(anns[-1]["result"]), anns[-1].get("lead_time") or 0, t["id"])
    return data


s = get_session()
review, original = load(REVIEW), load(ORIGINAL)

kept = adjusted = deleted = added = relabelled = 0
rows = []
for image, (final, seconds, task_id) in sorted(review.items()):
    preds = [p for p in s.get(f"{BASE_URL}/api/predictions/", params={"task": task_id}, timeout=30).json()
             if p.get("model_version") == MODEL]
    draft = boxes(preds[0]["result"]) if preds else []
    pairs = match(draft, final)
    k = sum(1 for i, j, sc in pairs if sc >= 0.95 and draft[i][0] == final[j][0])
    rl = sum(1 for i, j, sc in pairs if draft[i][0] != final[j][0])
    adj = len(pairs) - k - rl
    dl, ad = len(draft) - len(pairs), len(final) - len(pairs)
    old = original.get(image, ([], 0, None))
    kept += k; adjusted += adj; relabelled += rl; deleted += dl; added += ad
    rows.append([image, len(draft), k, adj, rl, dl, ad, len(final), len(old[0]), round(seconds, 1), round(old[1], 1)])

with OUT.open("w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([["image", "drafts", "kept", "adjusted", "relabelled", "deleted", "added",
                              "final_boxes", "lesson4_boxes", "seconds_review", "seconds_lesson4"]] + rows)

n_draft = sum(r[1] for r in rows)
t_review = sum(r[9] for r in rows)
t_old = sum(r[10] for r in rows)
print(f"\nBOX REVIEW REPORT - project {REVIEW} (Gemini drafts + you) vs project {ORIGINAL} (you alone)")
print(f"  Gemini drafts: {n_draft}")
print(f"    kept as-is:  {kept}")
print(f"    adjusted:    {adjusted}  (moved/resized)")
print(f"    relabelled:  {relabelled}")
print(f"    deleted:     {deleted}")
print(f"  Boxes you added: {added}")
print(f"  Final boxes: {sum(r[7] for r in rows)}   (Lesson 4: {sum(r[8] for r in rows)})")
print(f"  Time: {t_review:.0f}s with drafts vs {t_old:.0f}s in Lesson 4 "
      f"({t_review / len(rows):.1f}s vs {t_old / len(rows):.1f}s per image)")
if t_old:
    print(f"  Time saved: {1 - t_review / t_old:.0%}")
print("\n  Images where your final count differs from Lesson 4:")
diffs = [r for r in rows if r[7] != r[8]]
for r in diffs:
    print(f"    {r[0]}: now {r[7]} boxes, Lesson 4 had {r[8]}")
if not diffs:
    print("    (none)")
print(f"\nSaved: {OUT}")