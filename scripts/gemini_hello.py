from google import genai
from ls_api import load_env  # reuse our .env reader from Lesson 5

MODEL = "gemini-3.5-flash-lite"
client = genai.Client(api_key=load_env()["GEMINI_API_KEY"])

response = client.models.generate_content(
    model=MODEL,
    contents="In one sentence, what is data annotation in AI?",
)

print("Model: ", MODEL)
print("Answer:", response.text)

u = response.usage_metadata
print("\nTOKENS (what you'd pay for on a paid plan)")
print("  prompt:  ", u.prompt_token_count)
print("  thinking:", u.thoughts_token_count or 0)
print("  answer:  ", u.candidates_token_count)
print("  total:   ", u.total_token_count)