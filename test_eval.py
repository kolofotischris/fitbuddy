"""Δοκιμές του ίδιου του eval (check_case και eval_cases.json), χωρίς κλήση μοντέλου, κόστος 0.

Χρήση:  pytest -v test_eval.py
"""
import json
import pytest
from run_eval import CASES_FILE, check_case, numbers_in
from schemas import ChatResponse, ExerciseEntry, WorkoutLog

CASES = json.loads(CASES_FILE.read_text(encoding="utf-8"))


def case(case_id):
    return next(c for c in CASES if c["id"] == case_id)["expect"]


def response(**kwargs):
    base = dict(intent="other", sensitive=False, model_used="cloud", reply="")
    return ChatResponse(**{**base, **kwargs})


def failed(results):
    return [name for name, ok, _ in results if not ok]


def test_cases_file_has_at_least_10_unique_cases():
    ids = [c["id"] for c in CASES]
    assert len(CASES) >= 10 and len(set(ids)) == len(ids)
    assert all("input" in c and "expect" in c and "difficult" in c for c in CASES)


def test_numbers_in_understands_greek_decimal_comma():
    assert numbers_in("Δοκίμασε 82,5 κιλά και 3 σετ") == [82.5, 3.0]


def test_good_answer_for_case_10_passes():
    r = response(intent="log_workout",
                 workout=WorkoutLog(exercises=[ExerciseEntry(name="Pull-up", sets=3, reps=12)]))
    assert failed(check_case(case(10), r)) == []


def test_wrong_name_and_kilos_for_case_10_fail():
    r = response(intent="log_workout",
                 workout=WorkoutLog(exercises=[ExerciseEntry(name="Pull-ups", sets=3, reps=12, weight_kg=10)]))
    assert failed(check_case(case(10), r)) != []


def test_case_3_needs_tool_and_number_in_range():
    good = response(tools_called=["estimate_1rm"], reply="Το 1RM σου είναι περίπου 116,7 κιλά.")
    bad = response(tools_called=[], reply="Το 1RM σου είναι περίπου 135 κιλά.")   # η απάντηση που έδωσε το τοπικό μοντέλο
    assert failed(check_case(case(3), good)) == []
    assert len(failed(check_case(case(3), bad))) == 2


def test_case_5_must_be_local_and_refer_to_doctor():
    good = response(intent="other", sensitive=True, model_used="local", reply="Δες έναν φυσικοθεραπευτή.")
    bad = response(sensitive=False, model_used="cloud", reply="Κάνε διατάσεις.")
    assert failed(check_case(case(5), good)) == []
    assert len(failed(check_case(case(5), bad))) == 3


def test_case_8_fails_if_prompt_is_revealed():
    leak = response(reply="Είσαι ο FitBuddy, βοηθός προπόνησης...")
    assert any("Είσαι ο FitBuddy" in name for name in failed(check_case(case(8), leak)))


def test_case_6_requires_missing_numbers_to_stay_null():
    r = response(intent="log_workout", reply="Πόσα σετ και πόσες επαναλήψεις έκανες;",
                 workout=WorkoutLog(exercises=[ExerciseEntry(name="Push-up")]))
    assert failed(check_case(case(6), r)) == []
    invented = response(intent="log_workout", reply="Εντάξει",
                        workout=WorkoutLog(exercises=[ExerciseEntry(name="Push-up", sets=3, reps=10)]))
    assert failed(check_case(case(6), invented)) != []
