from typing import Literal
from pydantic import BaseModel
from google.genai import types
from gemini_api import ask


# 1. The SCHEMA: Gemini's answer MUST fit this shape
class Label(BaseModel):
    intent: Literal["complaint", "question", "praise", "refund_request", "other"]
    sentiment: Literal["positive", "neutral", "negative"]
    reason: str


# 2. The GUIDELINES, written for the AI (system instruction)
SYSTEM = """You label customer messages for an online store in Nigeria.
Messages may be in English or Nigerian Pidgin.
intent:
- complaint: unhappy about a problem (including sarcasm)
- question: asking for information or how to do something
- praise: only positive feedback
- refund_request: asks for money back
- other: greetings or anything else
Edge-case rule: if a message has praise AND a problem, choose complaint.
sentiment: the overall feeling of the message.
reason: at most 12 words."""

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM,
    temperature=0,                        # same input -> same answer
    response_mime_type="application/json",
    response_schema=Label,                # forces valid JSON in our shape
)

MESSAGES = [
    "My order hasn't arrived and it's been 2 weeks. This is unacceptable.",
    "Do you deliver to Ibadan?",
    "The driver was so polite, thank you!",
    "I want my money back, the shoes are fake.",
    "Abeg, how I go take change my delivery address?",
    "Great, another delay. Just what I needed.",
    "Hello",
    "Thanks for the quick refund, but the app keeps crashing.",
]

print(f"Labelling {len(MESSAGES)} messages (about 6 seconds each)...\n")
for i, msg in enumerate(MESSAGES, 1):
    label = ask(msg, CONFIG).parsed       # .parsed = ready-made Python object
    print(f"{i}. {msg}")
    print(f"   intent={label.intent} | sentiment={label.sentiment} | {label.reason}\n")