"""Shared helper: reads .env, logs in to Label Studio's API, returns a ready session."""
from pathlib import Path
import requests


def load_env(path=".env"):
    env = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    return env


ENV = load_env()
BASE_URL = ENV["LABEL_STUDIO_URL"].rstrip("/")


def get_session():
    # Step 1: trade the long-term PAT for a short-term access token
    r = requests.post(
        f"{BASE_URL}/api/token/refresh/",
        json={"refresh": ENV["LABEL_STUDIO_API_KEY"]},
        timeout=30,
    )
    r.raise_for_status()  # stops here with an error if the key is wrong
    access = r.json()["access"]

    # Step 2: every request from this session carries the access token
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {access}"
    return s