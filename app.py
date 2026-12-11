"""Το FitBuddy ως API: POST /chat επιστρέφει ChatResponse.

Χρήση:  uvicorn app:app --reload
        και στον browser: http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, HTTPException
from fitbuddy import chat
from schemas import ChatIn, ChatResponse

app = FastAPI(title="FitBuddy: βοηθός προπόνησης")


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
