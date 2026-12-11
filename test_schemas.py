"""Δοκιμές των σχημάτων χωρίς κλήση μοντέλου (κόστος 0, τρέχουν και χωρίς Ollama).

Χρήση:  pytest -v test_schemas.py
"""
import pytest
from pydantic import ValidationError
from schemas import ChatIn, ChatResponse, ExerciseEntry, LLMAnswer


def test_workout_from_json():
    raw = '{"intent": "log_workout", "reply": "Καταγράφηκε!", "workout": {"exercises": [' \
          '{"name": "Squat", "sets": 3, "reps": 8, "weight_kg": 80}]}}'
    answer = LLMAnswer.model_validate_json(raw)
    assert answer.workout.exercises[0].name == "Squat"
    assert answer.workout.exercises[0].weight_kg == 80
    assert answer.workout.date is None


def test_bodyweight_exercise_has_no_weight():
    entry = ExerciseEntry(name="Pull-up", sets=3, reps=12)
    assert entry.weight_kg is None


def test_rpe_must_be_1_to_10():
    with pytest.raises(ValidationError):
        ExerciseEntry(name="Squat", rpe=11)


def test_unknown_intent_is_rejected():
    with pytest.raises(ValidationError):
        LLMAnswer(intent="diet_plan", reply="...")


def test_model_used_only_local_or_cloud():
    with pytest.raises(ValidationError):
        ChatResponse(intent="other", sensitive=False, model_used="gpt", reply="...")


def test_empty_message_is_rejected():
    with pytest.raises(ValidationError):
        ChatIn(message="")
