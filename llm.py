"""Μία συνάρτηση για όλες τις κλήσεις μοντέλου: ζητά δομημένη απάντηση (Pydantic) μέσω LiteLLM.

Ίδια λογική με την extract_ticket της εβδομάδας 5: response_format, έλεγχος με Pydantic,
και μία δεύτερη προσπάθεια αν το JSON δεν είναι έγκυρο.
"""
import os
import time
from dotenv import load_dotenv, find_dotenv
from pydantic import ValidationError

load_dotenv(find_dotenv("settings.env"))
load_dotenv(override=True)
from litellm import completion, completion_cost

MODEL_CLOUD = os.getenv("MODEL", "anthropic/claude-haiku-5-5")
MODEL_LOCAL = os.getenv("MODEL_LOCAL", "ollama_chat/gemma3:4b")


def ask_structured(messages, schema, model, temperature=None):
    """Επιστρέφει (αντικείμενο του schema, δευτερόλεπτα, κόστος σε $)."""
    messages = list(messages)
    extra = {}
    if temperature is not None:
        extra["temperature"] = temperature
    if model.startswith("ollama"):
        # Τοπικά: http://localhost:11434 · στο docker-compose: http://ollama:11434
        extra["api_base"] = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
    start = time.perf_counter()
    cost = 0.0

    for attempt in range(2):
        resp = completion(model=model, messages=messages, response_format=schema, num_retries=3, **extra)
        cost += safe_cost(resp)
        raw = resp.choices[0].message.content
        try:
            return schema.model_validate_json(strip_fences(raw)), time.perf_counter() - start, cost
        except ValidationError as e:
            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": "Η απάντηση δεν ήταν έγκυρη: " + str(e) + "\nΔώσε μόνο έγκυρο JSON."})

    raise ValueError(f"Το μοντέλο {model} δεν έδωσε έγκυρο JSON ούτε στη δεύτερη προσπάθεια.")


def strip_fences(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    return raw


def safe_cost(resp):
    try:
        return completion_cost(completion_response=resp)
    except Exception:
        return 0.0
