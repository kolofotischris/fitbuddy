"""Βάζει ένα συνθετικό ιστορικό για να δοκιμαστεί το «τι να κάνω στην επόμενη προπόνηση» (δοκιμή 9 του scope).

Χρήση:  python seed_history.py
Δεν προσθέτει τίποτα αν υπάρχει ήδη ιστορικό για squat.
"""
import datetime
import history

if history.last_entry("Squat"):
    print("Υπάρχει ήδη ιστορικό για Squat. Δεν άλλαξε τίποτα.")
else:
    week_ago = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    history.save_entries(week_ago, [{"name": "Squat", "sets": 3, "reps": 8, "weight_kg": 80}])
    print(f"Προστέθηκε: Squat 3x8 με 80 κιλά ({week_ago}). Βάση: {history.db_path()}")
