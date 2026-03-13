"""
Optional FastAPI web service for the LLM Prompt Router.

Run with:
    uvicorn app:app --reload
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from router import handle_message

app = FastAPI(
    title="LLM Prompt Router",
    description="Classifies user intent and routes to a specialized AI persona.",
    version="1.0.0",
)


class MessageRequest(BaseModel):
    message: str


class RouteResponse(BaseModel):
    intent: str
    confidence: float
    response: str


@app.post("/route", response_model=RouteResponse)
async def route(req: MessageRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message must not be empty.")
    result = handle_message(req.message)
    return RouteResponse(**result)


@app.get("/health")
async def health():
    return {"status": "ok"}
