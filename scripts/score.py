import csv
from collections import Counter
from itertools import combinations

GOLD_FILE = "data/qc/answer_key_v2.csv"  # v2: img_14 = person (guideline rule 3)


def load(path, column):
    with open(path, encoding="utf-8") as f:
        return {row["image"]: row[column].strip().lower() for row in csv.DictReader(f)}


def load_times(path):
    with open(path, encoding="utf-8") as f:
        return {row["image"]: float(row["seconds"]) for row in csv.DictReader(f)}


gold = load(GOLD_FILE, "true_class")
FILES = {
    "A": "exports/labels_v1.csv",
    "B": "data/qc/annotator_B.csv",
    "C": "data/qc/annotator_C.csv",
    "G": "exports/gemini_labels.csv",  # G = Gemini
}
team = {name: load(path, "label") for name, path in FILES.items()}
times = {name: load_times(path) for name, path in FILES.items()}
print(f"Answer key: {GOLD_FILE}")

# ---------- ACCURACY ----------
print("\nACCURACY vs ANSWER KEY")
print("-" * 40)
for name, labels in team.items():
    wrong = [img for img, true in gold.items() if labels.get(img) != true]
    correct = len(gold) - len(wrong)
    print(f"Annotator {name}: {correct}/{len(gold)} = {correct / len(gold):.0%}")
    for img in wrong:
        print(f"    {img}: said '{labels.get(img)}', answer is '{gold[img]}'")

# ---------- CONFUSION MATRIX ----------
classes = ["person", "car", "food", "animal", "building"]
print("\nCONFUSION MATRIX (all annotators combined)")
print("rows = correct answer, columns = what annotators said")
print(f"{'':<10}" + "".join(f"{c:>9}" for c in classes))
for true_c in classes:
    row = ""
    for said_c in classes:
        n = sum(1 for labels in team.values() for img, t in gold.items()
                if t == true_c and labels.get(img) == said_c)
        row += f"{n:>9}"
    print(f"{true_c:<10}{row}")


# ---------- COHEN'S KAPPA ----------
def cohen_kappa(x, y):
    images = list(gold)
    n = len(images)
    p_observed = sum(x[i] == y[i] for i in images) / n
    count_x = Counter(x[i] for i in images)
    count_y = Counter(y[i] for i in images)
    p_chance = sum(count_x[c] * count_y[c] for c in count_x) / (n * n)
    return p_observed, p_chance, (p_observed - p_chance) / (1 - p_chance)


print("\nCOHEN'S KAPPA (agreement between annotators, luck removed)")
for a, b in combinations(team, 2):
    po, pe, k = cohen_kappa(team[a], team[b])
    print(f"{a} vs {b}: agree {po:.0%}, chance {pe:.0%}, kappa = {k:.3f}")

# ---------- MAJORITY VOTE (ties = DISPUTED) ----------
print("\nMAJORITY VOTE (only showing tasks where annotators disagreed)")
final = {}
for img in gold:
    votes = [labels.get(img) for labels in team.values()]
    top_label, top_count = Counter(votes).most_common(1)[0]
    final[img] = top_label if top_count > len(team) / 2 else "DISPUTED"  # needs MORE than half
    if top_count < len(team):
        print(f"  {img}: votes {votes} -> {final[img]}  (answer key: {gold[img]})")

correct = sum(final[i] == gold[i] for i in gold)
print(f"Majority vote accuracy: {correct}/{len(gold)} = {correct / len(gold):.0%}")
with open("exports/labels_final.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image", "final_label", "votes_" + "_".join(team)])
    for img in gold:
        w.writerow([img, final[img], "|".join(labels.get(img) for labels in team.values())])
print("Saved: exports/labels_final.csv")

# ---------- TIME CHECKS ----------
TOO_FAST = 1.5
print(f"\nTIME CHECKS (too fast = under {TOO_FAST}s, too slow = over 2x own average)")
for name, t in times.items():
    avg = sum(t.values()) / len(t)
    fast = [i for i in t if t[i] < TOO_FAST]
    slow = [i for i in t if t[i] > 2 * avg]
    fast_wrong = [i for i in fast if team[name].get(i) != gold[i]]
    print(f"Annotator {name}: average {avg:.1f}s")
    print(f"    too fast: {fast}  ({len(fast_wrong)} of them wrong)")
    print(f"    too slow: {slow}")