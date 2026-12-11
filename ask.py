"""Ένα μήνυμα από το terminal, χωρίς server.

Χρήση:  python ask.py "Σήμερα έκανα squat 3x8 με 80 κιλά"
"""
import sys
from fitbuddy import chat

message = "Σήμερα έκανα squat 3x8 με 80 κιλά και πάγκο 4x6 με 60"
if len(sys.argv) > 1:
    message = " ".join(sys.argv[1:])

response, seconds, cost = chat(message)
print(response.model_dump_json(indent=2))
print(f"\n[{response.model_used}] {seconds:.1f}s | ${cost:.6f}")
