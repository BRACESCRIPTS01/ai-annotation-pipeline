from pathlib import Path
from ls_api import BASE_URL, get_session

LABEL_CONFIG = """
<View>
  <Image name="image" value="$image"/>
  <Choices name="category" toName="image" choice="single" showInline="true">
    <Choice value="Person" hotkey="1"/>
    <Choice value="Car" hotkey="2"/>
    <Choice value="Food" hotkey="3"/>
    <Choice value="Animal" hotkey="4"/>
    <Choice value="Building" hotkey="5"/>
  </Choices>
</View>
"""

s = get_session()

# 1. CREATE the project (POST = create)
r = s.post(f"{BASE_URL}/api/projects/", json={
    "title": "API Project - Classification",
    "description": "Created by a Python script, no clicking.",
    "label_config": LABEL_CONFIG,
}, timeout=30)
print("Create project:", r.status_code)
r.raise_for_status()
project_id = r.json()["id"]
print("New project ID:", project_id)

# 2. UPLOAD all images in one request
image_paths = sorted(Path("data/images").glob("*.jpg"))
files = [(p.name, (p.name, p.open("rb"), "image/jpeg")) for p in image_paths]  # unique field name per file
r = s.post(f"{BASE_URL}/api/projects/{project_id}/import", files=files, timeout=120)
for _, (_, f, _) in files:
    f.close()
print("Upload images:", r.status_code)
r.raise_for_status()
print("Tasks created:", r.json().get("task_count"))
print(f"Open it: {BASE_URL}/projects/{project_id}/")