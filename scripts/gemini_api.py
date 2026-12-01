"""Shared Gemini helper: one client, polite pacing, automatic retries."""
import time
from google import genai
from google.genai import errors
from ls_api import load_env

MODEL = "gemini-3.5-flash-lite"
SECONDS_BETWEEN_CALLS = 6  # about 10 requests per minute, under the free limit

client = genai.Client(api_key=load_env()["GEMINI_API_KEY"])


def ask(contents, config, retries=3):
    for attempt in range(1, retries + 1):
        try:
            response = client.models.generate_content(model=MODEL, contents=contents, config=config)
            time.sleep(SECONDS_BETWEEN_CALLS)
            return response
        except errors.APIError as e:
            if e.code in (429, 500, 503) and attempt < retries:
                wait = 30 * attempt
                print(f"    got error {e.code}, waiting {wait}s then retrying ({attempt}/{retries})")
                time.sleep(wait)
            else:
                raise