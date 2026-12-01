"""Production pipeline: export -> convert to YOLO -> validate -> report.
Safe to run by hand, from Task Scheduler, or many times in a row (idempotent)."""
import json
import logging
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

# 0. Always work from the project folder (Task Scheduler starts somewhere else)
ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)

PROJECT_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 2  # default: your box project
CLASSES = []  # filled from the project's labeling setup (same order as in Label Studio)
OUT = Path("exports/pipeline")
TINY_BOX = 0.001  # boxes smaller than 0.1% of the image get a warning

# 1. LOGGING: to the screen AND to logs/pipeline.log
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(message)s",
    handlers=[logging.FileHandler("logs/pipeline.log", encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger("pipeline")


def stage_export():
    from ls_api import BASE_URL, get_session
    s = get_session()
    r = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}/export", params={"exportType": "JSON"}, timeout=120)
    r.raise_for_status()
    tasks = r.json()
    config = s.get(f"{BASE_URL}/api/projects/{PROJECT_ID}", timeout=30).json()["label_config"]
    CLASSES[:] = re.findall(r'<Label[^>]*value="([^"]+)"', config)
    log.info("export: classes from project = %s", CLASSES)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"project{PROJECT_ID}_latest.json").write_text(json.dumps(tasks, indent=1), encoding="utf-8")
    log.info("export: %d tasks downloaded from project %d", len(tasks), PROJECT_ID)
    return tasks


def stage_convert(tasks):
    labels_dir = OUT / "yolo" / "labels"
    labels_dir.mkdir(parents=True, exist_ok=True)
    (OUT / "yolo" / "classes.txt").write_text("\n".join(CLASSES) + "\n")
    boxes = []  # (image, class_name, xc, yc, w, h)
    for t in tasks:
        image = t["file_upload"].split("-", 1)[1]
        lines = []
        results = t["annotations"][0]["result"] if t["annotations"] else []
        for r in results:
            if r["type"] != "rectanglelabels":
                continue
            v = r["value"]
            name = v["rectanglelabels"][0]
            xc, yc = (v["x"] + v["width"] / 2) / 100, (v["y"] + v["height"] / 2) / 100
            w, h = v["width"] / 100, v["height"] / 100
            lines.append(f"{CLASSES.index(name)} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}")
            boxes.append((image, name, xc, yc, w, h))
        (labels_dir / (Path(image).stem + ".txt")).write_text("\n".join(lines) + "\n")
    log.info("convert: %d boxes written as YOLO files", len(boxes))
    return boxes


def stage_validate(tasks, boxes):
    problems = 0
    for t in tasks:
        image = t["file_upload"].split("-", 1)[1]
        if not t["annotations"]:
            log.warning("validate: %s has NO annotation", image)
            problems += 1
        if not Path("data/boxes", image).exists():
            log.warning("validate: %s is missing from data/boxes", image)
            problems += 1
    for image, name, xc, yc, w, h in boxes:
        if w <= 0 or h <= 0:
            log.warning("validate: %s has an empty %s box", image, name)
            problems += 1
        if xc - w / 2 < -0.001 or xc + w / 2 > 1.001 or yc - h / 2 < -0.001 or yc + h / 2 > 1.001:
            log.warning("validate: %s has a %s box outside the image", image, name)
            problems += 1
        if w * h < TINY_BOX:
            log.warning("validate: %s has a tiny %s box (%.4f of image)", image, name, w * h)
            problems += 1
    log.info("validate: %d problem(s) found", problems)
    return problems


def stage_report(tasks, boxes, problems, seconds):
    counts = Counter(b[1] for b in boxes)
    lines = [
        f"PIPELINE REPORT - {time.strftime('%Y-%m-%d %H:%M')}",
        f"Project: {PROJECT_ID}",
        f"Tasks: {len(tasks)}",
        f"Boxes: {len(boxes)}  " + "  ".join(f"{c}={counts.get(c, 0)}" for c in CLASSES),
        f"Problems: {problems}",
        f"Run time: {seconds:.1f}s",
    ]
    (OUT / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log.info("report: saved %s", OUT / "report.txt")
    return lines


def main():
    start = time.time()
    log.info("===== pipeline started =====")
    stage = "export"
    try:
        tasks = stage_export()
        stage = "convert"
        boxes = stage_convert(tasks)
        stage = "validate"
        problems = stage_validate(tasks, boxes)
        stage = "report"
        for line in stage_report(tasks, boxes, problems, time.time() - start):
            print("   ", line)
    except Exception:
        log.exception("PIPELINE FAILED at stage '%s'", stage)
        return 1  # exit code 1 = failure
    log.info("===== pipeline finished OK in %.1fs =====", time.time() - start)
    return 0  # exit code 0 = success


if __name__ == "__main__":
    sys.exit(main())