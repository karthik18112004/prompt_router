# LLM-Powered Prompt Router

A Python service that intelligently routes user messages to specialized AI expert personas using a two-step **classify → respond** pipeline.

```
User Message
    │
    ▼
┌──────────────────┐
│  classify_intent  │  ← lightweight LLM call, returns JSON
│  (gpt-4o-mini)   │    {"intent": "code", "confidence": 0.92}
└────────┬─────────┘
         │
         ▼  intent label
┌──────────────────────────────────────────────────────┐
│               route_and_respond                       │
│  code ──► 🧑‍💻 Code Expert system prompt              │
│  data ──► 📊 Data Analyst system prompt              │  ← second LLM call
│  writing ► ✍️  Writing Coach system prompt           │
│  career ─► 💼 Career Advisor system prompt           │
│  unclear ► 🤔 Clarifying question prompt             │
└─────────────────────┬────────────────────────────────┘
                      │
                      ▼
             Final Response + route_log.jsonl entry
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your OpenAI API key

```bash
cp .env.example .env
# edit .env and add your OPENAI_API_KEY
export OPENAI_API_KEY=sk-...
```

### 3. Run

```bash
# Interactive REPL
python cli.py

# Single message
python cli.py "how do i reverse a linked list in python?"

# Run the full 18-message test suite
python cli.py --test

# Start the FastAPI web service
uvicorn app:app --reload
```

### 4. Docker

```bash
# Build
docker build -t prompt-router .

# Interactive CLI
docker run -it -e OPENAI_API_KEY=$OPENAI_API_KEY prompt-router

# Test suite
docker run -e OPENAI_API_KEY=$OPENAI_API_KEY prompt-router python cli.py --test

# Web API on port 8000
docker run -p 8000:8000 -e OPENAI_API_KEY=$OPENAI_API_KEY \
  prompt-router uvicorn app:app --host 0.0.0.0
```

---

## Project Structure

```
prompt_router/
├── prompts.py          # All system prompts + classifier prompt (config)
├── router.py           # classify_intent(), route_and_respond(), handle_message()
├── cli.py              # Interactive REPL + --test mode
├── app.py              # FastAPI web service (POST /route)
├── requirements.txt
├── Dockerfile
├── .env.example
├── route_log.jsonl     # Auto-created; one JSON object per request
└── README.md
```

---

## Expert Personas

| Intent | Persona | Focus |
|--------|---------|-------|
| `code` | 🧑‍💻 Code Expert | Production-quality code, error handling, idiomatic style |
| `data` | 📊 Data Analyst | Statistics, visualizations, step-by-step calculations |
| `writing` | ✍️ Writing Coach | Diagnose issues; never rewrite; clarity & concision |
| `career` | 💼 Career Advisor | Actionable advice, clarifying questions, no platitudes |
| `unclear` | 🤔 Clarifier | Asks one focused question to determine the correct intent |

---

## Configuration

All settings are environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(required)* | Your OpenAI API key |
| `ROUTER_MODEL` | `gpt-4o-mini` | Model for both LLM calls |
| `CONFIDENCE_THRESHOLD` | `0.7` | Below this, intent is treated as `unclear` |
| `LOG_FILE` | `route_log.jsonl` | Path for the JSONL log |

---

## Stretch Features Implemented

- **Confidence threshold** — messages below 0.7 confidence fall through to the `unclear` path.
- **Manual override** — prefix any message with `@code`, `@data`, `@writing`, or `@career` to bypass the classifier (confidence set to 1.0).
- **FastAPI web UI** — `POST /route` endpoint with Pydantic validation and automatic `/docs` OpenAPI UI.
- **18 test messages** — includes clear, ambiguous, typo-ridden, multi-intent, very short, and override inputs.

---

## Log Format (`route_log.jsonl`)

Each line is a self-contained JSON object:

```json
{
  "timestamp": "2026-03-13T10:22:01.123456+00:00",
  "intent": "code",
  "confidence": 0.94,
  "user_message": "how do i sort a list of objects in python?",
  "final_response": "You can sort a list of objects using the `key` parameter..."
}
```

---

## Core Requirements Checklist

| # | Requirement | Status |
|---|-------------|--------|
| 1 | ≥ 4 distinct expert system prompts in a config structure | ✅ (`prompts.py` — 4 experts + unclear) |
| 2 | `classify_intent(message)` returns `{"intent", "confidence"}` | ✅ (`router.py`) |
| 3 | `route_and_respond(message, intent)` selects prompt & generates response | ✅ (`router.py`) |
| 4 | `unclear` intent triggers a clarifying question (no guessing) | ✅ |
| 5 | All decisions logged to `route_log.jsonl` (intent, confidence, user_message, final_response) | ✅ |
| 6 | Malformed/non-JSON classifier response → graceful fallback to `unclear` | ✅ |
