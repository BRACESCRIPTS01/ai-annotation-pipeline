import csv
import time
from pathlib import Path
from typing import Literal
from pydantic import BaseModel
from google.genai import types
from gemini_api import ask, SECONDS_BETWEEN_CALLS


class ImageLabel(BaseModel):
    label: Literal["Person", "Car", "Food", "Animal", "Building"]
    reason: str


# Your guidelines_v2.md, rewritten as a prompt
SYSTEM = """You are an image annotator. Give each image ONE label for its main subject:
Person, Car, Food, Animal, or Building.
Follow these rules in order (guidelines v2):
1. Label what fills MOST of the image.
2. Label what you SEE, not what the place is used for
   (a restaurant building = Building, not Food).
3. If a person and an animal are both clear and about the same size, choose Person.
reason: at most 12 words."""

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM,
    temperature=0,
    response_mime_type="application/json",
    response_schema=ImageLabel,
)

images = sorted(Path("data/images").glob("*.jpg"))
print(f"Gemini is labelling {len(images)} images (about 7 seconds each)...\n")

rows = []
for path in images:
    image_part = types.Part.from_bytes(data=path.read_bytes(), mime_type="image/jpeg")
    start = time.time()
    result = ask([image_part, "Label this image."], CONFIG).parsed
    seconds = time.time() - start - SECONDS_BETWEEN_CALLS  # remove the polite pause
    rows.append((path.name, result.label, round(seconds, 1)))
    print(f"{path.name}: {result.label:<9} ({seconds:.1f}s)  {result.reason}")

# Same format as the annotator files, so score.py can read it
with open("exports/gemini_labels.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image", "label", "seconds"])
    w.writerows(rows)
print("\nSaved: exports/gemini_labels.csv")