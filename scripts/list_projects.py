from ls_api import BASE_URL, get_session

s = get_session()
print("Logged in to", BASE_URL)

r = s.get(f"{BASE_URL}/api/projects/", timeout=30)
print("Status code:", r.status_code)
r.raise_for_status()

data = r.json()
projects = data["results"] if isinstance(data, dict) else data

print(f"\n{'ID':<4} {'TITLE':<40} {'TASKS':>6} {'DONE':>6}")
print("-" * 58)
for p in projects:
    print(f"{p['id']:<4} {p['title']:<40} {p.get('task_number', 0):>6} "
          f"{p.get('num_tasks_with_annotations', 0):>6}")