import sys
from datetime import datetime
from pathlib import Path
from ls_api import BASE_URL, get_session

project_id = int(sys.argv[1]) if len(sys.argv) > 1 else 2  # default: your box project
s = get_session()
stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
Path("exports").mkdir(exist_ok=True)

for export_type, ext in [("JSON", "json"), ("YOLO", "zip")]:
    r = s.get(f"{BASE_URL}/api/projects/{project_id}/export",
              params={"exportType": export_type}, timeout=120)
    print(f"{export_type} export: status {r.status_code}")
    r.raise_for_status()
    out = Path(f"exports/api_project{project_id}_{export_type.lower()}_{stamp}.{ext}")
    out.write_bytes(r.content)
    print(f"    saved {out} ({len(r.content):,} bytes)")