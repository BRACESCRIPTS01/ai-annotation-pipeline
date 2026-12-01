"""Ask Gemini to draw boxes (Person / Car / Animal) on the 12 images in data/boxes.
Saves the answers to exports/gemini_boxes.json.  Images already done are skipped,
so if it stops halfway (quota, internet), just run it again - no calls are wasted."""
import json
import time
from pathlib import Path

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field

from ls_api import ENV

MODEL = "gemini-3.5-flash-lite"
OUT = Path("exports/gemini_boxes.json")
PAUSE = 6  # seconds between calls (stays under the free-tier per-minute limit)
PROMPT = (
    "Detect every Person, Car and Animal in this image. Use exactly one of these labels: "
    "Person, Car, Animal. Give each object a box_2d as [ymin, xmin, ymax, xmax] normalized to 0-1000. "
    "Skip other objects. If there are none, return an empty list."
)


class Box(BaseModel):
    label: str = Field(description="Person, Car or Animal")
    box_2d: list[int] = Field(description="[ymin, xmin, ymax, xmax] normalized to 0-1000")


class Boxes(BaseModel):
    boxes: list[Box]


client = genai.Client(api_key=ENV["GEMINI_API_KEY"])
results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

for path in sorted(Path("data/boxes").glob("*.jpg")):
    if path.name in results:
        print(f"{path.name}: already done, skipped")
        continue
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=[types.Part.from_bytes(data=path.read_bytes(), mime_type="image/jpeg"), PROMPT],
                config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=Boxes),
            )
            break
        except errors.APIError as e:
            if e.code in (429, 500, 503) and attempt < 3:
                print(f"{path.name}: error {e.code}, waiting 30s then retry {attempt}/2")
                time.sleep(30)
            else:
                raise
    boxes = json.loads(response.text)["boxes"]
    results[path.name] = boxes
    OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")  # save after EVERY image
    print(f"{path.name}: {len(boxes)} box(es) " + ", ".join(b["label"] for b in boxes))
    time.sleep(PAUSE)

print(f"\nDone: {len(results)} images saved in {OUT}")