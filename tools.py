"""Τα εργαλεία του FitBuddy. Όλοι οι υπολογισμοί και οι κανόνες είναι κώδικας, όχι μοντέλο.

Το μοντέλο ΔΕΝ υπολογίζει 1RM, όγκο ή νέο βάρος: τα εργαλεία δίνουν τους αριθμούς
και το μοντέλο μόνο τους εξηγεί στον αθλητή.

Εργαλεία:
  find_exercise / resolve_target  αναζήτηση στη βιβλιοθήκη (data/exercises.json)
  estimate_1rm                    εκτίμηση 1RM (τύπος Epley)
  volume                          όγκος προπόνησης
  suggest_next_load               ο κανόνας αύξησης φορτίου (+2,5 κιλά)
  get_program                     σταθερά προγράμματα αρχαρίων (data/programs.json)
Το ιστορικό (SQLite) είναι στο history.py.
"""
import difflib
import json
import re
import unicodedata
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Ο κανόνας αύξησης φορτίου. Αλλάζει εδώ, σε ένα σημείο.
LOAD_STEP_KG = 2.5
HARD_RPE = 9          # αν η προηγούμενη προπόνηση ήταν τόσο βαριά ή πιο βαριά, το βάρος μένει ίδιο

GROUP_WORDS = {
    "legs": ["ποδι", "ποδα", "legs", "leg day", "podia"],
    "chest": ["στηθ", "chest", "stithos"],
    "back": ["πλατ", "ραχ", "back"],
    "shoulders": ["ωμ", "shoulder"],
    "arms": ["χερι", "μπρατσ", "arms", "biceps", "triceps"],
    "core": ["κοιλ", "core", "abs"],
}


def _load(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


EXERCISES = _load("exercises.json")
PROGRAMS = _load("programs.json")


def normalize(text):
    """Πεζά και χωρίς τόνους."""
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def _key(text):
    """Κλειδί αναζήτησης: «Pull-ups», «pull ups» και «pullups» γίνονται όλα «pullups»."""
    return re.sub(r"[\s\-_]+", "", normalize(text))


def _build_index():
    index = {}
    for ex in EXERCISES:
        for name in [ex["name_en"], ex["name_el"], *ex["aliases"]]:
            index[_key(name)] = ex
    return index


INDEX = _build_index()


def find_exercise(name):
    """Επιστρέφει την άσκηση της βιβλιοθήκης ή None. Δέχεται πληθυντικό, greeklish και μικρά λάθη."""
    if not name:
        return None
    key = _key(name)
    if not key:
        return None
    for candidate in (key, key[:-1] if key.endswith("s") else None, key[:-2] if key.endswith("es") else None):
        if candidate and candidate in INDEX:
            return INDEX[candidate]
    close = difflib.get_close_matches(key, INDEX.keys(), n=1, cutoff=0.85)
    return INDEX[close[0]] if close else None


def resolve_target(text):
    """Μια άσκηση ή μια μυϊκή ομάδα («πόδια», «πλάτη») γίνεται λίστα ασκήσεων. Άγνωστο → []."""
    if not text:
        return []
    found = find_exercise(text)
    if found:
        return [found]
    clean = normalize(text)
    for group, words in GROUP_WORDS.items():
        if any(re.search(r"(^|\W)" + re.escape(w), clean) for w in words):
            return [ex for ex in EXERCISES if ex["group"] == group]
    return []


def exercise_info(ex):
    return {"name_en": ex["name_en"], "name_el": ex["name_el"], "muscles": ex["muscles"],
            "equipment": ex["equipment"], "bodyweight": ex["bodyweight"]}


def estimate_1rm(weight_kg, reps):
    """Τύπος Epley: 1RM = βάρος x (1 + επαναλήψεις / 30). Άκυρη είσοδος → None."""
    if weight_kg is None or reps is None or weight_kg <= 0 or reps < 1:
        return None
    if reps == 1:
        return round(float(weight_kg), 1)
    return round(weight_kg * (1 + reps / 30), 1)


def volume(sets, reps, weight_kg):
    """Όγκος σε κιλά (σετ x επαναλήψεις x βάρος). Χωρίς βάρος (σωματικό βάρος): σύνολο επαναλήψεων."""
    total = sets * reps
    if weight_kg is None:
        return {"total_reps": total, "volume_kg": None}
    return {"total_reps": total, "volume_kg": round(total * weight_kg, 1)}


def suggest_next_load(last, ex):
    """Ο κανόνας αύξησης φορτίου, από κώδικα. `last` είναι η τελευταία καταγραφή από το ιστορικό."""
    reps, weight, rpe = last.get("reps"), last.get("weight_kg"), last.get("rpe")
    base = {"exercise": ex["name_en"],
            "last": {"date": last.get("date"), "sets": last.get("sets"), "reps": reps,
                     "weight_kg": weight, "rpe": rpe}}
    if ex["bodyweight"] or weight is None:
        return {**base, "next_weight_kg": None, "next_reps": reps + 1 if reps else None,
                "rule": "άσκηση σωματικού βάρους: +1 επανάληψη ανά σετ"}
    if rpe is not None and rpe >= HARD_RPE:
        return {**base, "next_weight_kg": weight, "next_reps": reps,
                "rule": f"η τελευταία φορά ήταν πολύ βαριά (RPE {rpe}): ίδιο βάρος"}
    return {**base, "next_weight_kg": round(weight + LOAD_STEP_KG, 1), "next_reps": reps,
            "rule": f"ήπια αύξηση +{LOAD_STEP_KG} κιλά"}


def get_program(days_per_week=None):
    """Σταθερό πρόγραμμα αρχαρίων από το data/programs.json. Χωρίς προτίμηση: το πρώτο (full body)."""
    if days_per_week:
        for program in PROGRAMS:
            if program["days_per_week"] == days_per_week:
                return program
    return PROGRAMS[0]
