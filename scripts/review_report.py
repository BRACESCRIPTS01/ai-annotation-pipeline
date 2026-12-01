"""How did AI pre-labelling go? Compares Gemini's drafts, your final answers and the answer key.
Usage:  python scripts/review_report.py [project_id]      (default: project 3)"""
import csv
import sys
from pathlib import Path

from ls_api import BASE_URL, get_session

PROJECT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 3
MODEL = "gemini-3.5-flash-lite"
GOLD_FILE = Path("data/qc/answer_key_v2.csv")
OLD_AVG = 5.9  # your average seconds per image in Lesson 2 (no drafts)
OUT = Path(f"exports/review_project{PROJECT_ID}.csv")

with GOLD_FILE.open(encoding="utf-8-sig", newline="") as f:
    gold = {r["image"]: r["true_class"].strip().lower() for r in csv.DictReader(f)}

s = get_session()
tasks = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}/export", params={"exportType": "JSON"}, timeout=120).json()

rows = []
for t in tasks:
    image = t["data"]["image"].split("/")[-1].split("-", 1)[-1]
    anns = [a for a in t["annotations"] if not a.get("was_cancelled") and a["result"]]
    if not anns:
        print(f"  {image}: not reviewed yet - skipped")
        continue
    final = anns[-1]["result"][0]["value"]["choices"][0]
    seconds = anns[-1].get("lead_time") or 0
    preds = s.get(f"{BASE_URL}/api/predictions/", params={"task": t["id"]}, timeout=30).json()
    preds = [p for p in preds if p.get("model_version") == MODEL]
    draft = preds[0]["result"][0]["value"]["choices"][0] if preds else ""
    truth = gold.get(image, "")
    rows.append({"image": image, "gemini_draft": draft, "your_final": final, "gold": truth,
                 "kept": draft == final, "draft_ok": draft.lower() == truth,
                 "final_ok": final.lower() == truth, "seconds": round(seconds, 1)})

rows.sort(key=lambda r: r["image"])
with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

n = len(rows)
kept = sum(r["kept"] for r in rows)
avg = sum(r["seconds"] for r in rows) / n
print(f"\nAI PRE-LABELLING REPORT - project {PROJECT_ID}, {n} images")
print(f"  Accept rate (kept Gemini's draft): {kept}/{n} = {kept / n:.0%}")
print(f"  Gemini draft accuracy vs key:      {sum(r['draft_ok'] for r in rows)}/{n}")
print(f"  Your final accuracy vs key:        {sum(r['final_ok'] for r in rows)}/{n}")
print(f"  Your average time: {avg:.1f}s per image  (Lesson 2 without drafts: {OLD_AVG}s)")
print(f"  Time saved: {(1 - avg / OLD_AVG):.0%}")

for r in rows:
    if not r["kept"]:
        verdict = "GOOD FIX" if r["final_ok"] else "MADE IT WORSE" if r["draft_ok"] else "still wrong"
        print(f"  CHANGED {r['image']}: {r['gemini_draft']} -> {r['your_final']}  (key: {r['gold']}) {verdict}")
    elif not r["draft_ok"]:
        print(f"  ANCHORING {r['image']}: kept wrong draft {r['gemini_draft']} (key: {r['gold']})")
print(f"\nSaved: {OUT}")