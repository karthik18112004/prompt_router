"""
LLM-Powered Prompt Router
Classifies user intent and routes to a specialized expert persona.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from google import genai

from prompts import CLASSIFIER_PROMPT, SYSTEM_PROMPTS


# ── Configuration ──────────────────────────────────────────────────────────────

MODEL = os.getenv("ROUTER_MODEL", "gemini-2.5-flash")
LOG_FILE = Path(os.getenv("LOG_FILE", "route_log.jsonl"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# ── Intent Classification ──────────────────────────────────────────────────────

def classify_intent(message: str) -> dict:
    """
    Classify the user's intent using the Gemini model.

    Returns:
        {"intent": str, "confidence": float}
    """

    # Manual override
    override_match = re.match(r"^@(\w+)\s+", message.strip())
    if override_match:
        label = override_match.group(1).lower()
        if label in SYSTEM_PROMPTS:
            return {"intent": label, "confidence": 1.0, "_override": True}

    try:

        prompt = f"""
{CLASSIFIER_PROMPT}

User message:
{message}

Return only valid JSON.
"""

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        raw = response.text.strip()

        # Remove markdown code fences if present
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()

        parsed = json.loads(raw)

        intent = str(parsed.get("intent", "unclear")).lower()
        confidence = float(parsed.get("confidence", 0.0))

        if intent not in SYSTEM_PROMPTS:
            intent = "unclear"
            confidence = 0.0

        if confidence < CONFIDENCE_THRESHOLD and intent != "unclear":
            intent = "unclear"

        return {"intent": intent, "confidence": confidence}

    except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
        print(f"[classifier] JSON parse error: {exc}", file=sys.stderr)
        return {"intent": "unclear", "confidence": 0.0}

    except Exception as exc:
        print(f"[classifier] Unexpected error: {exc}", file=sys.stderr)
        return {"intent": "unclear", "confidence": 0.0}


# ── Routing & Response Generation ─────────────────────────────────────────────

def route_and_respond(message: str, intent: dict) -> str:
    """
    Route the request to the correct expert persona and generate response.
    """

    label = intent.get("intent", "unclear")

    clean_message = re.sub(r"^@\w+\s+", "", message.strip())

    system_prompt = SYSTEM_PROMPTS.get(label, SYSTEM_PROMPTS["unclear"])

    prompt = f"""
{system_prompt}

User message:
{clean_message}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return response.text.strip()


# ── Logging ───────────────────────────────────────────────────────────────────

def log_route(user_message: str, intent: dict, final_response: str) -> None:

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "intent": intent.get("intent"),
        "confidence": intent.get("confidence"),
        "user_message": user_message,
        "final_response": final_response,
    }

    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


# ── Public API ─────────────────────────────────────────────────────────────────

def handle_message(message: str) -> dict:
    """
    Full pipeline:
    classify → route → respond → log
    """

    intent = classify_intent(message)

    response = route_and_respond(message, intent)

    log_route(message, intent, response)

    return {
        "intent": intent["intent"],
        "confidence": intent["confidence"],
        "response": response,
    }