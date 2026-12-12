"""Βάζει συνθετικό ιστορικό για να δοκιμαστεί το «τι να κάνω στην επόμενη προπόνηση» (δοκιμή 9 του scope).

Χρήση:  python seed_history.py             (Squat 3x8 με 80 κιλά, πριν από 7 ημέρες)
        python seed_history.py maria       (το ιστορικό ενός φανταστικού προφίλ από το data/profiles.json)
Προφίλ: maria, nikos, dimitris.
Αν υπάρχει ήδη ιστορικό για την πρώτη άσκηση, δεν προσθέτει τίποτα (δεν διπλογράφεται).
"""
import datetime
import json
import sys
from pathlib import Path

import history

if len(sys.argv) > 1:
    profiles = json.loads((Path(__file__).parent / "data" / "profiles.json").read_text(encoding="utf-8"))
    profile = next((p for p in profiles if p["id"] == sys.argv[1]), None)
    if profile is None:
        sys.exit("Άγνωστο προφίλ. Διαλέξτε ένα από: " + ", ".join(p["id"] for p in profiles))
    first = profile["history"][0]["name"]
    if history.last_entry(first):
        print(f"Υπάρχει ήδη ιστορικό για {first}. Δεν άλλαξε τίποτα.")
    else:
        for row in profile["history"]:
            history.save_entries(row["day"], [{k: v for k, v in row.items() if k != "day"}])
        print(f"Προστέθηκαν {len(profile['history'])} γραμμές για το προφίλ {profile['name']}. Βάση: {history.db_path()}")
elif history.last_entry("Squat"):
    print("Υπάρχει ήδη ιστορικό για Squat. Δεν άλλαξε τίποτα.")
else:
    week_ago = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    history.save_entries(week_ago, [{"name": "Squat", "sets": 3, "reps": 8, "weight_kg": 80}])
    print(f"Προστέθηκε: Squat 3x8 με 80 κιλά ({week_ago}). Βάση: {history.db_path()}")
