from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

YOLO_DIR = Path("exports/yolo_labelstudio")
IMG_DIR = Path("data/boxes")
OUT_DIR = Path("exports/preview")
OUT_DIR.mkdir(exist_ok=True)

classes = YOLO_DIR.joinpath("classes.txt").read_text().split()
colors = {"Person": "red", "Car": "blue", "Animal": "lime"}
font = ImageFont.load_default(size=18)

for label_file in sorted(YOLO_DIR.glob("labels/*.txt")):
    image_name = label_file.stem.split("-", 1)[1] + ".jpg"  # remove random prefix
    img = Image.open(IMG_DIR / image_name).convert("RGB")
    W, H = img.size
    draw = ImageDraw.Draw(img)
    lines = label_file.read_text().strip().splitlines()
    for line in lines:
        class_id, xc, yc, w, h = line.split()
        name = classes[int(class_id)]
        # YOLO (centre, 0-1 fractions) -> pixel corners
        xc, yc = float(xc) * W, float(yc) * H
        w, h = float(w) * W, float(h) * H
        x1, y1, x2, y2 = xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2
        draw.rectangle([x1, y1, x2, y2], outline=colors[name], width=3)
        draw.text((x1 + 4, y1 + 2), name, fill=colors[name], font=font,
                  stroke_width=2, stroke_fill="black")
    img.save(OUT_DIR / image_name)
    print(f"{image_name}: {len(lines)} boxes")

print(f"Saved previews to {OUT_DIR}")