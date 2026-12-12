"""Το FitBuddy ως API και σελίδα chat.

Χρήση:  uvicorn app:app --reload
        σελίδα chat: http://127.0.0.1:8000/      Swagger: http://127.0.0.1:8000/docs
"""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fitbuddy import chat
from schemas import ChatIn, ChatResponse

app = FastAPI(title="FitBuddy: βοηθός προπόνησης")

STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(body: ChatIn):
    try:
        response, _, _ = chat(body.message)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Το μοντέλο δεν απάντησε: {type(e).__name__}")
    return response
