# AI Annotation & Automation Pipeline

An end-to-end data-annotation project: hand labelling, quality control, AI pre-labelling, model training and human-in-the-loop review, all automated with Python and Label Studio.

> Self-directed learning project. The Python scripts were built with AI coding tools; I designed the workflow, ran every step, reviewed the labels and checked the results.

## What this project shows

| Skill | What I did | Result |
|---|---|---|
| Annotation | Labelled 20 images (classification) and 12 images with bounding boxes (Person / Car / Animal) in Label Studio | 25 boxes, later improved to 29 |
| Guidelines & QC | Wrote annotation guidelines (v2), practised agreement scoring and reached Cohen's kappa 0.875 against a simulated second annotator |
| Formats | Converted between Label Studio JSON, YOLO and CSV | `scripts/convert_to_yolo.py` |
| Automation | Label Studio API scripts, a daily scheduled pipeline and a webhook listener | `scripts/pipeline.py`, `scripts/webhook_listener.py` |
| LLM pre-labelling | Gemini API drafts labels and boxes; a human reviews them | Boxes: 88% recall, 76% precision, average IoU 0.88; review kept 27 of 29 drafts |
| Model training | Trained a YOLO26 detector on Google Colab (GPU) from my reviewed boxes | `exports/best.pt` |
| Active learning | Pre-labelled 19 new images and sent the least confident ones to review first | `scripts/upload_yolo_predictions.py` |
| Human-in-the-loop | Measured whether model confidence predicts its mistakes | See the key finding below |

## Key finding (human-in-the-loop)

The YOLO model was **96% precise but found only 39% of objects** (24 of 62). Its mistakes were mostly *missed* objects, which a confidence score cannot flag. Images with low, medium and no predictions all had a similar number of errors.

**Decision:** do not auto-accept "confident" predictions from this model; a human reviews 100% of images. Auto-accept is only safe once spot checks prove it, and the next step is to retrain on the newly reviewed boxes to improve recall. (`scripts/hitl_report.py`, `exports/hitl_project5.csv`)

## Workflow

```
images -> Label Studio (human labels) -> QC scripts (agreement, gold key)
       -> AI pre-labels (Gemini / YOLO) -> human review -> export (JSON / YOLO / CSV)
       -> measure: precision, recall, IoU, time saved -> retrain
```

## Folders

- `scripts/`: all Python scripts (API, pre-labelling, comparison, reports, pipeline)
- `docs/guidelines_v2.md`: annotation guidelines with edge-case rules
- `data/qc/`: annotator labels and gold answer keys used for QC
- `exports/`: label exports, review reports, comparison CSVs and the trained model

## Run it

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
# create a .env file with LABEL_STUDIO_URL, LABEL_STUDIO_API_KEY and GEMINI_API_KEY (never commit it)
python scripts\list_projects.py
```

## Tools

Label Studio, Python, Gemini API, Ultralytics YOLO26, Google Colab, PowerShell, Windows Task Scheduler

## Data

The images are from Wikimedia Commons under their own licences and are **not included** in this repository. Only labels, scripts and reports are shared.
