"""Ένα μήνυμα από το terminal, χωρίς server.

Χρήση:  python ask.py "Σήμερα έκανα squat 3x8 με 80 κιλά"
"""
import sys
from fitbuddy import chat
from privacy import check_sensitive

args = sys.argv[1:]
why = "--why" in args          # δείχνει ΓΙΑΤΙ το μήνυμα πήγε local ή cloud (ένας επιπλέον τοπικός έλεγχος, δωρεάν)
if why:
    args.remove("--why")

message = "Σήμερα έκανα squat 3x8 με 80 κιλά και πάγκο 4x6 με 60"
if len(args) > 0:
    message = " ".join(args)

if why:
    sensitive, reason = check_sensitive(message)
    print(f"[απόρρητο] sensitive={sensitive} · {reason}\n")

response, seconds, cost = chat(message)
print(response.model_dump_json(indent=2))
print(f"\n[{response.model_used}] {seconds:.1f}s | ${cost:.6f}")
