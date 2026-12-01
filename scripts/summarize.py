import json
import csv
from collections import Counter

# 1. Load the Label Studio export
with open("exports/labels_v1.json", encoding="utf-8") as f:
    tasks = json.load(f)

# 2. Pull out image name, label, and time for each task
rows = []
for t in tasks:
    image = t["file_upload"].split("-", 1)[1]  # remove random prefix
    if t["annotations"] and t["annotations"][0]["result"]:
        ann = t["annotations"][0]
        label = ann["result"][0]["value"]["choices"][0]
        seconds = ann["lead_time"]
    else:
        label, seconds = "(none)", 0
    rows.append((image, label, seconds))

rows.sort()

# 3. Print a clean table
print(f"{'IMAGE':<12} {'LABEL':<10} {'SECONDS':>8}")
print("-" * 32)
for image, label, seconds in rows:
    print(f"{image:<12} {label:<10} {seconds:>8.1f}")

# 4. Print stats
total = sum(r[2] for r in rows)
print("-" * 32)
print(f"Images labelled: {len(rows)}")
print(f"Total time: {total:.0f} seconds ({total / 60:.1f} minutes)")
print(f"Average per image: {total / len(rows):.1f} seconds")
print("Label counts:", dict(Counter(r[1] for r in rows)))

# 5. Save a simple CSV (clients love CSV)
with open("exports/labels_v1.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image", "label", "seconds"])
    w.writerows(rows)
print("Saved: exports/labels_v1.csv")