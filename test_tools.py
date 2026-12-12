"""Δοκιμές των εργαλείων και του ιστορικού χωρίς κλήση μοντέλου (κόστος 0).

Χρήση:  pytest -v test_tools.py
"""
import json
import pytest
import history
import tools
from schemas import Extraction, ExerciseEntry, OneRMQuery, WorkoutLog
from fitbuddy import run_tools


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Κάθε δοκιμή παίρνει δική της, κενή βάση: το αληθινό ιστορικό δεν πειράζεται."""
    monkeypatch.setenv("FITBUDDY_DB", str(tmp_path / "test.db"))


# --- βιβλιοθήκη ασκήσεων ---

def test_library_has_about_30_exercises():
    assert len(tools.EXERCISES) == 30


@pytest.mark.parametrize("name,expected", [
    ("Pull-ups", "Pull-up"),        # το πρόβλημα που είδαμε στο /chat
    ("pull ups", "Pull-up"),
    ("έλξεις", "Pull-up"),
    ("deadlift", "Deadlift"),
    ("Squats", "Squat"),
    ("κάμψεις", "Push-up"),
    ("lunges", "Lunge"),
    ("πάγκο", "Bench Press"),
])
def test_find_exercise_normalizes_names(name, expected):
    assert tools.find_exercise(name)["name_en"] == expected


def test_unknown_exercise_is_none():
    assert tools.find_exercise("κολύμπι") is None
    assert tools.find_exercise("") is None


def test_bodyweight_flag():
    assert tools.find_exercise("pull-up")["bodyweight"] is True
    assert tools.find_exercise("squat")["bodyweight"] is False


def test_resolve_target_muscle_group():
    names = [ex["name_en"] for ex in tools.resolve_target("ποδιών")]
    assert "Squat" in names and "Deadlift" in names
    assert tools.resolve_target("κάτι τυχαίο") == []


def test_deadlift_muscles_match_scope_test_2():
    muscles = " ".join(tools.find_exercise("deadlift")["muscles"])
    for word in ("οπίσθιους", "γλουτούς", "ραχιαίους"):
        assert word in muscles


def test_programs_only_use_library_exercises():
    for program in tools.PROGRAMS:
        for day in program["days"]:
            for item in day["exercises"]:
                assert tools.find_exercise(item["exercise"]) is not None, item["exercise"]


def test_profiles_and_samples_are_consistent():
    profiles = json.loads((tools.DATA_DIR / "profiles.json").read_text(encoding="utf-8"))
    assert len(profiles) == 3
    for profile in profiles:
        for row in profile["history"]:
            assert tools.find_exercise(row["name"])["name_en"] == row["name"], row["name"]
    lines = (tools.DATA_DIR.parent / "samples" / "messages.txt").read_text(encoding="utf-8").splitlines()
    messages = [l for l in lines if l.strip() and not l.startswith("#")]
    assert len(messages) >= 20


# --- υπολογισμοί ---

def test_1rm_scope_test_3():
    assert 110 <= tools.estimate_1rm(100, 5) <= 120


def test_1rm_single_rep_and_invalid():
    assert tools.estimate_1rm(100, 1) == 100
    assert tools.estimate_1rm(0, 5) is None
    assert tools.estimate_1rm(100, 0) is None


def test_volume():
    assert tools.volume(3, 8, 80) == {"total_reps": 24, "volume_kg": 1920.0}
    assert tools.volume(3, 12, None) == {"total_reps": 36, "volume_kg": None}


# --- κανόνας αύξησης φορτίου ---

def test_next_load_adds_2_5_kg():
    ex = tools.find_exercise("squat")
    result = tools.suggest_next_load({"sets": 3, "reps": 8, "weight_kg": 80, "rpe": None}, ex)
    assert result["next_weight_kg"] == 82.5            # δοκιμή 9 του scope: 82-85 κιλά
    assert result["next_reps"] == 8


def test_next_load_keeps_weight_when_too_hard():
    ex = tools.find_exercise("squat")
    result = tools.suggest_next_load({"sets": 3, "reps": 8, "weight_kg": 80, "rpe": 9}, ex)
    assert result["next_weight_kg"] == 80


def test_next_load_bodyweight_adds_a_rep():
    ex = tools.find_exercise("pull-up")
    result = tools.suggest_next_load({"sets": 3, "reps": 12, "weight_kg": None, "rpe": None}, ex)
    assert result["next_weight_kg"] is None and result["next_reps"] == 13


# --- ιστορικό SQLite ---

def test_history_save_and_last_entry():
    assert history.last_entry("Squat") is None
    history.save_entries("2026-12-01", [{"name": "Squat", "sets": 3, "reps": 8, "weight_kg": 77.5}])
    history.save_entries("2026-12-08", [{"name": "Squat", "sets": 3, "reps": 8, "weight_kg": 80}])
    assert history.last_entry("Squat")["weight_kg"] == 80
    assert len(history.get_history("Squat")) == 2


# --- ο agent: ο κώδικας διαλέγει τα εργαλεία (χωρίς μοντέλο) ---

def test_run_tools_logs_and_normalizes_workout():
    extraction = Extraction(intent="log_workout", workout=WorkoutLog(exercises=[
        ExerciseEntry(name="Pull-ups", sets=3, reps=12, weight_kg=0)]))
    facts, called, workout = run_tools(extraction)
    assert workout.exercises[0].name == "Pull-up"
    assert workout.exercises[0].weight_kg is None      # σωματικό βάρος: ποτέ κιλά
    assert "save_workout" in called
    assert history.last_entry("Pull-up")["reps"] == 12
    assert facts["bodyweight"] == ["Pull-up"]


def test_run_tools_incomplete_workout_is_not_saved():
    extraction = Extraction(intent="log_workout", workout=WorkoutLog(exercises=[ExerciseEntry(name="κάμψεις")]))
    facts, called, workout = run_tools(extraction)     # δοκιμή 6 του scope
    assert facts["incomplete"] == [{"exercise": "Push-up", "missing": ["σετ", "επαναλήψεις"]}]
    assert "save_workout" not in called
    assert history.last_entry("Push-up") is None


def test_run_tools_1rm():
    extraction = Extraction(intent="ask_exercise", one_rm=OneRMQuery(weight_kg=100, reps=5))
    facts, called, _ = run_tools(extraction)
    assert "estimate_1rm" in called
    assert 110 <= facts["one_rm"]["estimated_1rm_kg"] <= 120


def test_run_tools_plan_next_uses_history():
    history.save_entries("2026-12-05", [{"name": "Squat", "sets": 3, "reps": 8, "weight_kg": 80}])
    extraction = Extraction(intent="plan_next", target="πόδια")
    facts, called, _ = run_tools(extraction)           # δοκιμή 9 του scope
    assert "get_history" in called and "suggest_next_load" in called
    assert facts["next_workout"][0]["next_weight_kg"] == 82.5


def test_run_tools_plan_next_without_history():
    facts, called, _ = run_tools(Extraction(intent="plan_next", target="πόδια"))
    assert "no_history_for" in facts and "suggest_next_load" not in called


def test_run_tools_program():
    facts, called, _ = run_tools(Extraction(intent="other", wants_program=True))
    assert called == ["get_program"]
    assert facts["program"]["level"] == "αρχάριος"


def test_run_tools_facts_are_json_serializable():
    extraction = Extraction(intent="log_workout", wants_program=True, workout=WorkoutLog(exercises=[
        ExerciseEntry(name="lunges", sets=3, reps=10, weight_kg=20)]))
    facts, _, _ = run_tools(extraction)
    json.dumps(facts, ensure_ascii=False)
