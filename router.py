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

from openai import OpenAI

from prompts import CLASSIFIER_PROMPT, SYSTEM_PROMPTS

# ── Configuration ──────────────────────────────────────────────────────────────
MODEL = os.getenv("ROUTER_MODEL", "gpt-4o-mini")
LOG_FILE = Path(os.getenv("LOG_FILE", "route_log.jsonl"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

client = OpenAI()  # uses OPENAI_API_KEY from environment


# ── Intent Classification ──────────────────────────────────────────────────────

def classify_intent(message: str) -> dict:
    """
    Classify the user's intent by calling the LLM with a focused classifier prompt.

    Returns a dict: {"intent": str, "confidence": float}
    Falls back to {"intent": "unclear", "confidence": 0.0} on any error.
    """
    # --- Manual @intent override ---
    override_match = re.match(r"^@(\w+)\s+", message.strip())
    if override_match:
        label = override_match.group(1).lower()
        if label in SYSTEM_PROMPTS:
            return {"intent": label, "confidence": 1.0, "_override": True}

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": CLASSIFIER_PROMPT},
                {"role": "user", "content": message},
            ],
            temperature=0.0,
            max_tokens=60,
        )
        raw = response.choices[0].message.content.strip()

        # Strip markdown code fences if the model wrapped the JSON anyway
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()

        parsed = json.loads(raw)

        intent = str(parsed.get("intent", "unclear")).lower()
        confidence = float(parsed.get("confidence", 0.0))

        # Guard: unknown intent label → unclear
        if intent not in SYSTEM_PROMPTS:
            intent = "unclear"
            confidence = 0.0

        # Confidence threshold check
        if confidence < CONFIDENCE_THRESHOLD and intent != "unclear":
            intent = "unclear"

        return {"intent": intent, "confidence": confidence}

    except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
        print(f"[classifier] JSON parse error — defaulting to 'unclear': {exc}",
              file=sys.stderr)
        return {"intent": "unclear", "confidence": 0.0}
    except Exception as exc:  # API errors, network issues, etc.
        print(f"[classifier] Unexpected error: {exc}", file=sys.stderr)
        return {"intent": "unclear", "confidence": 0.0}


# ── Routing & Response Generation ─────────────────────────────────────────────

def route_and_respond(message: str, intent: dict) -> str:
    """
    Select the expert persona that matches *intent* and generate a response.
    If intent is 'unclear', ask a clarifying question instead.

    Returns the final response string.
    """
    label = intent.get("intent", "unclear")

    # Strip @override prefix before sending to the expert
    clean_message = re.sub(r"^@\w+\s+", "", message.strip())

    system_prompt = SYSTEM_PROMPTS.get(label, SYSTEM_PROMPTS["unclear"])

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": clean_message},
        ],
        temperature=0.7,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()


# ── Logging ───────────────────────────────────────────────────────────────────

def log_route(user_message: str, intent: dict, final_response: str) -> None:
    """Append a single JSON line to route_log.jsonl."""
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
    Full pipeline: classify → route → respond → log.

    Returns a dict with keys: intent, confidence, response.
    """
    intent = classify_intent(message)
    response = route_and_respond(message, intent)
    log_route(message, intent, response)
    return {
        "intent": intent["intent"],
        "confidence": intent["confidence"],
        "response": response,
    }
