"""Στέλνει όλα τα μηνύματα του samples/messages.txt στο FitBuddy και δείχνει έναν πίνακα:
πού πήγε το καθένα (local ή cloud), ποιο intent βγήκε και ποια εργαλεία κλήθηκαν.

Τρέχει με προσωρινή βάση ιστορικού, φορτωμένη με το προφίλ «maria», οπότε οι ερωτήσεις για την επόμενη
προπόνηση έχουν ιστορικό και το αληθινό σου ιστορικό δεν πειράζεται.

Χρήση:  python samples.py              (όλα τα μηνύματα)
        python samples.py --limit 5    (μόνο τα πρώτα 5)
Κόστος: λίγα σεντ για όλα. Τα τοπικά κοστίζουν 0.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import history
from fitbuddy import chat

ROOT = Path(__file__).parent
lines = (ROOT / "samples" / "messages.txt").read_text(encoding="utf-8").splitlines()
messages = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
if "--limit" in sys.argv:
    messages = messages[:int(sys.argv[sys.argv.index("--limit") + 1])]

profiles = json.loads((ROOT / "data" / "profiles.json").read_text(encoding="utf-8"))
maria = next(p for p in profiles if p["id"] == "maria")

total_cost = total_seconds = 0.0
with tempfile.TemporaryDirectory() as tmp:
    os.environ["FITBUDDY_DB"] = os.path.join(tmp, "samples.db")
    for row in maria["history"]:
        history.save_entries(row["day"], [{k: v for k, v in row.items() if k != "day"}])

    print(f"{len(messages)} μηνύματα · ιστορικό: προφίλ {maria['name']}\n")
    print(f"{'#':>2}  {'μήνυμα':<46} {'μοντέλο':<7} {'intent':<13} {'s':>5}  εργαλεία")
    for i, message in enumerate(messages, 1):
        try:
            r, seconds, cost = chat(message)
            total_cost += cost
            total_seconds += seconds
            print(f"{i:>2}  {message[:46]:<46} {r.model_used:<7} {r.intent:<13} {seconds:>5.1f}  {', '.join(r.tools_called) or '-'}")
        except Exception as e:
            print(f"{i:>2}  {message[:46]:<46} ΣΦΑΛΜΑ: {type(e).__name__}")

print(f"\nΣύνολο: {total_seconds:.1f}s | ${total_cost:.4f}")
