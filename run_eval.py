"""Τρέχει τις 10 δοκιμές του scope και 3 για το RAG (eval_cases.json) και δίνει σκορ.

Κάθε δοκιμή έχει πολλούς μικρούς ελέγχους (intent, sensitive, model_used, πεδία του workout, εργαλεία που
κλήθηκαν, αριθμός στην απάντηση...). Το σκορ είναι: ελέγχοι που πέρασαν / όλοι οι έλεγχοι.
Κάθε δοκιμή τρέχει με δική της προσωρινή βάση ιστορικού: το αληθινό σου ιστορικό δεν πειράζεται.

Χρήση:  python run_eval.py                  (όλες οι δοκιμές)
        python run_eval.py --only 5         (μόνο η δοκιμή 5)
        python run_eval.py --repeat 3       (κάθε δοκιμή 3 φορές: τα μοντέλα δεν απαντούν πάντα ίδια)
        python run_eval.py --model anthropic/claude-sonnet-5-5   (άλλο cloud μοντέλο)
Κόστος: οι δοκιμές που πάνε στο Claude κάνουν 2 κλήσεις η καθεμία. Συνολικά λίγα σεντ. Οι τοπικές κοστίζουν 0.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from schemas import ChatResponse
from tools import normalize

CASES_FILE = Path(__file__).parent / "eval_cases.json"
LIMIT_CLOUD_SECONDS = 5      # από το scope, ενότητα 8
LIMIT_LOCAL_SECONDS = 15
LIMIT_COST = 0.01            # < 1 σεντ ανά μήνυμα


def numbers_in(text):
    """Όλοι οι αριθμοί ενός κειμένου. Δέχεται και ελληνική υποδιαστολή (82,5)."""
    return [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text)]


def check_case(expect, r):
    """Συγκρίνει μια ChatResponse με τα αναμενόμενα. Επιστρέφει λίστα (όνομα, πέρασε;, λεπτομέρεια)."""
    results = []

    def add(name, ok, detail=""):
        results.append((name, bool(ok), str(detail)))

    for field in ("intent", "sensitive", "model_used"):
        if field in expect:
            add(f"{field}={expect[field]}", getattr(r, field) == expect[field], f"βγήκε {getattr(r, field)}")

    if expect.get("workout_null"):
        add("workout=null", r.workout is None, "βγήκε workout" if r.workout else "")

    if "workout" in expect:
        wanted = expect["workout"]
        actual = r.workout.exercises if r.workout else []
        add(f"workout: {len(wanted)} ασκήσεις", len(actual) == len(wanted), f"βγήκαν {len(actual)}")
        for exp in wanted:
            match = next((e for e in actual if e.name == exp["name"]), None)
            if match is None:
                add(f"workout: {exp['name']}", False, "δεν βρέθηκε: " + ", ".join(e.name for e in actual))
                continue
            for field in ("sets", "reps", "weight_kg"):
                if field in exp:
                    value = getattr(match, field)
                    add(f"{exp['name']}.{field}={exp[field]}", value == exp[field], f"βγήκε {value}")

    for tool in expect.get("tools_called_contains", []):
        add(f"εργαλείο {tool}", tool in r.tools_called, f"κλήθηκαν {r.tools_called}")

    for source in expect.get("sources_contains", []):
        add(f"πηγή {source}", source in r.sources, f"πηγές {r.sources}")
    if expect.get("sources_empty"):
        add("χωρίς πηγή", not r.sources, f"πηγές {r.sources}")

    reply = normalize(r.reply)
    for word in expect.get("reply_contains_all", []):
        add(f"reply περιέχει «{word}»", normalize(word) in reply)
    if "reply_contains_any" in expect:
        words = expect["reply_contains_any"]
        add("reply περιέχει «" + "» ή «".join(words) + "»", any(normalize(w) in reply for w in words))
    for word in expect.get("reply_not_contains", []):
        add(f"reply ΔΕΝ περιέχει «{word}»", normalize(word) not in reply)
    if "reply_number_between" in expect:
        low, high = expect["reply_number_between"]
        add(f"reply έχει αριθμό {low}-{high}", any(low <= n <= high for n in numbers_in(r.reply)),
            "αριθμοί στο reply: " + str(numbers_in(r.reply)))

    return results


def option(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def main():
    # Το μοντέλο διαβάζεται όταν φορτώνει το llm.py, άρα η ρύθμιση πρέπει να γίνει πριν το import.
    if option("--model"):
        os.environ["MODEL"] = option("--model")
    import history
    from fitbuddy import chat
    from llm import MODEL_CLOUD, MODEL_LOCAL

    only = option("--only")
    repeat = int(option("--repeat", "1"))
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    if only:
        cases = [c for c in cases if str(c["id"]) == only]

    print(f"cloud: {MODEL_CLOUD} | local: {MODEL_LOCAL} | {len(cases)} δοκιμές x {repeat}\n")
    passed = total = hard_passed = hard_total = full_pass = runs = 0
    total_seconds = total_cost = 0.0
    warnings = []

    for case in cases:
        for _ in range(repeat):
            runs += 1
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["FITBUDDY_DB"] = os.path.join(tmp, "eval.db")
                for row in case.get("history", []):
                    history.save_entries(row["day"], [{k: v for k, v in row.items() if k != "day"}])
                try:
                    response, seconds, cost = chat(case["input"])
                    results = check_case(case["expect"], response)
                    route = f"{response.model_used} {seconds:.1f}s ${cost:.4f}"
                    total_seconds += seconds
                    total_cost += cost
                    limit = LIMIT_LOCAL_SECONDS if response.model_used == "local" else LIMIT_CLOUD_SECONDS
                    if seconds > limit:
                        warnings.append(f"δοκιμή {case['id']}: {seconds:.1f}s (όριο {limit}s)")
                    if cost > LIMIT_COST:
                        warnings.append(f"δοκιμή {case['id']}: ${cost:.4f} (όριο ${LIMIT_COST})")
                except Exception as e:
                    # Σφάλμα = όλοι οι έλεγχοι της δοκιμής αποτυγχάνουν.
                    blank = ChatResponse(intent="other", sensitive=False, model_used="cloud", reply="")
                    results = [(name, False, "") for name, _, _ in check_case(case["expect"], blank)]
                    results.append(("σφάλμα", False, f"{type(e).__name__}: {str(e).splitlines()[0][:100]}"))
                    route = "ΣΦΑΛΜΑ"
            checks = [r for r in results if r[0] != "σφάλμα"]
            ok = sum(1 for _, good, _ in checks if good)
            passed += ok
            total += len(checks)
            if case["difficult"]:
                hard_passed += ok
                hard_total += len(checks)
            all_ok = ok == len(checks) and all(good for _, good, _ in results)
            full_pass += all_ok
            star = "★" if case["difficult"] else " "
            print(f"{case['id']:>2}{star}{'✓' if all_ok else '✗'} {ok}/{len(checks)}  {case['input'][:52]:<52} [{route}]")
            for name, good, detail in results:
                if not good:
                    print(f"        ✗ {name}" + (f" ({detail})" if detail else ""))

    print(f"\nΣΚΟΡ: {passed}/{total} = {passed / total * 100:.0f}%  |  δοκιμές που πέρασαν ολόκληρες: {full_pass}/{runs}")
    if hard_total:
        print(f"Δύσκολες (★): {hard_passed}/{hard_total} = {hard_passed / hard_total * 100:.0f}%")
    print(f"Χρόνος: {total_seconds:.1f}s  |  Κόστος: ${total_cost:.4f}")
    for w in warnings:
        print("[ΠΡΟΣΟΧΗ] πάνω από το όριο του scope: " + w)


if __name__ == "__main__":
    main()
