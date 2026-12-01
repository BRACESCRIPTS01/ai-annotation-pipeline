"""Human-in-the-loop report: does the model's confidence really tell us where its mistakes are?
Compares YOLO's drafts with your reviewed boxes, grouped by confidence, and tests auto-accept thresholds.
Usage:  python scripts/hitl_report.py [project_id]      (default: project 5)"""
import csv
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

PROJECT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 5
MODEL = "yolo26n-lesson9"
OUT = Path(f"exports/hitl_project{PROJECT_ID}.csv")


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


s = get_session()
tasks = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}/export", params={"exportType": "JSON"}, timeout=120).json()

rows = []
for t in tasks:
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
    anns = [a for a in t["annotations"] if not a.get("was_cancelled")]
    if not anns:
        print(f"  {image}: not reviewed yet - skipped")
        continue
    final = boxes(anns[-1]["result"])
    preds = [p for p in s.get(f"{BASE_URL}/api/predictions/", params={"task": t["id"]}, timeout=30).json()
             if p.get("model_version") == MODEL]
    draft = boxes(preds[0]["result"]) if preds else []
    score = preds[0].get("score", 1.0) if preds else 1.0
    # a draft is CORRECT if it overlaps one of your final boxes (IoU >= 0.5) with the same label
    pairs = sorted(((iou(d[1], f[1]), i, j) for i, d in enumerate(draft) for j, f in enumerate(final)), reverse=True)
    used_d, used_f = set(), set()
    for sc, i, j in pairs:
        if sc >= 0.5 and i not in used_d and j not in used_f and draft[i][0] == final[j][0]:
            used_d.add(i); used_f.add(j)
    correct = len(used_d)
    wrong = len(draft) - correct    # deleted, moved a lot, or relabelled
    missed = len(final) - correct   # boxes YOU had to add
    group = ("EMPTY (no drafts)" if not draft else "low  (<0.50)" if score < 0.5
             else "mid  (0.50-0.89)" if score < 0.9 else "high (>=0.90)")
    rows.append({"image": image, "score": round(score, 2), "group": group, "drafts": len(draft),
                 "final": len(final), "correct": correct, "wrong": wrong, "missed": missed,
                 "perfect": wrong == 0 and missed == 0, "seconds": round(anns[-1].get("lead_time") or 0, 1)})

rows.sort(key=lambda r: r["score"])
with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

n_draft = sum(r["drafts"] for r in rows)
n_final = sum(r["final"] for r in rows)
n_ok = sum(r["correct"] for r in rows)
print(f"\nHITL REPORT - project {PROJECT_ID}, {len(rows)} images reviewed")
print(f"  Model drafts: {n_draft}   correct: {n_ok}   your final boxes: {n_final}")
print(f"  Precision (drafts that were right): {n_ok / max(n_draft, 1):.0%}")
print(f"  Recall (your boxes the model found): {n_ok / max(n_final, 1):.0%}")

print("\n  BY CONFIDENCE GROUP          images  perfect  wrong  missed  avg time")
for g in ["low  (<0.50)", "mid  (0.50-0.89)", "high (>=0.90)", "EMPTY (no drafts)"]:
    G = [r for r in rows if r["group"] == g]
    if G:
        print(f"    {g:<26} {len(G):>5}  {sum(r['perfect'] for r in G):>7}  {sum(r['wrong'] for r in G):>5}"
              f"  {sum(r['missed'] for r in G):>6}  {sum(r['seconds'] for r in G) / len(G):>6.1f}s")

print("\n  WHAT IF we auto-accepted (no human) every image scoring at least T?")
for T in (0.5, 0.7, 0.9):
    auto = [r for r in rows if r["score"] >= T]
    slipped = sum(r["wrong"] + r["missed"] for r in auto)
    print(f"    T={T}: {len(auto):>2} of {len(rows)} images skip review -> {slipped} box errors slip through")
    noempty = [r for r in auto if r["drafts"] > 0]
    print(f"           (if EMPTY images always go to a human: {len(noempty)} skip -> "
          f"{sum(r['wrong'] + r['missed'] for r in noempty)} errors)")
print(f"\nSaved: {OUT}")