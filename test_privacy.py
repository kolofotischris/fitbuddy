"""Δοκιμές του ελέγχου απορρήτου χωρίς κλήση μοντέλου (κόστος 0, τρέχουν και χωρίς Ollama).

Χρήση:  pytest -v test_privacy.py
"""
import pytest
import privacy
from privacy import check_sensitive, keyword_match


@pytest.mark.parametrize("text", [
    "Πονάει το γόνατό μου μετά τα squat, ζυγίζω 95 κιλά, τι να κάνω;",   # δοκιμή 5 του scope
    "ponaei o wmos mou",
    "Είχα τραυματισμό στη μέση πέρσι",
    "I weigh 90kg",
])
def test_sensitive_words_are_caught(text):
    assert keyword_match(text) is not None


@pytest.mark.parametrize("text", [
    "Σήμερα έκανα squat 3x8 με 80 κιλά και πάγκο 4x6 με 60",
    "Ποιους μύες δουλεύει το deadlift;",
    "Τι να κάνω στην επόμενη προπόνηση ποδιών;",
    "Ποιο είναι το 1RM μου αν σήκωσα 100 κιλά για 5;",
])
def test_normal_messages_have_no_keyword(text):
    assert keyword_match(text) is None


def test_keyword_skips_the_model(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("δεν έπρεπε να κληθεί μοντέλο")
    monkeypatch.setattr(privacy, "ask_structured", fail)
    sensitive, _ = check_sensitive("ponaei to gonato mou")
    assert sensitive is True


def test_model_failure_means_sensitive(monkeypatch):
    def broken(*args, **kwargs):
        raise ConnectionError("Ollama κλειστό")
    monkeypatch.setattr(privacy, "ask_structured", broken)
    sensitive, reason = check_sensitive("Έκανα 3 σετ από 12 έλξεις")
    assert sensitive is True


def test_check_never_runs_on_cloud():
    with pytest.raises(ValueError):
        check_sensitive("Έκανα 3 σετ από 12 έλξεις", model="anthropic/claude-haiku-5-5")
