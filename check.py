"""Έλεγχος περιβάλλοντος: πακέτα, κλειδιά, Ollama, ένα ευαίσθητο μήνυμα και ο έλεγχος απορρήτου, όλα τοπικά (κόστος 0).

Χρήση:  python check.py
"""
import os
import importlib
import urllib.request

for name in ["litellm", "dotenv", "pydantic", "fastapi", "uvicorn", "pytest", "chromadb", "rank_bm25"]:
    try:
        importlib.import_module(name)
        print("[OK]       πακέτο", name)
    except ImportError:
        print("[ΠΡΟΣΟΧΗ]  λείπει το πακέτο", name, "→ pip install -r requirements.txt")

from llm import MODEL_CLOUD, MODEL_LOCAL
from fitbuddy import chat
from privacy import check_sensitive

key = os.getenv("ANTHROPIC_API_KEY", "")
if key and not key.startswith("DUMMY"):
    print("[INFO]      ANTHROPIC_API_KEY: υπάρχει")
else:
    print("[INFO]      ANTHROPIC_API_KEY: λείπει (χωρίς αυτό απαντούν μόνο τα ευαίσθητα μηνύματα, τοπικά)")

ollama = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
try:
    urllib.request.urlopen(ollama, timeout=3)
    print(f"[OK]       Ollama στο {ollama}")
except Exception:
    print(f"[ΠΡΟΣΟΧΗ]  το Ollama δεν απαντά στο {ollama}: ανοίξτε την εφαρμογή Ollama")

try:
    import rag
    found = rag.search_docs("Τι σημαίνει RPE;", k=1)
    print(f"[OK]       RAG: {rag.EMBED_MODEL}, «Τι σημαίνει RPE;» → {found[0]['source']}")
except Exception as e:
    print(f"[ΠΡΟΣΟΧΗ]  RAG: {type(e).__name__}: {str(e).splitlines()[0][:120]}")
    print("           → ollama pull embeddinggemma, και στα Windows το Visual C++ Runtime (README, Τρόπος Β)")

print(f"[INFO]      cloud: {MODEL_CLOUD} | local: {MODEL_LOCAL}")
# Μόνο τοπικές κλήσεις εδώ (κόστος 0). Το Claude το δοκιμάζετε με το ask.py.
try:
    response, seconds, cost = chat("Πονάει ο ώμος μου")
    print(f"[OK]       {MODEL_LOCAL}: ευαίσθητο μήνυμα → {response.model_used} ({seconds:.1f}s)")
except Exception as e:
    print(f"[ΠΡΟΣΟΧΗ]  {MODEL_LOCAL}: {type(e).__name__}: {str(e).splitlines()[0][:120]}")

try:
    sensitive, reason = check_sensitive("Έκανα 3 σετ από 12 έλξεις")
    route = "local" if sensitive else "cloud"
    print(f"[OK]       έλεγχος απορρήτου: «Έκανα 3 σετ από 12 έλξεις» → {route} ({reason})")
except Exception as e:
    print(f"[ΠΡΟΣΟΧΗ]  έλεγχος απορρήτου: {type(e).__name__}: {str(e).splitlines()[0][:120]}")
