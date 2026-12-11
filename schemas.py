"""Τα σχήματα (Pydantic) του FitBuddy, όπως στην ενότητα 6 του scope.

Δύο επίπεδα:
- LLMAnswer: ό,τι γράφει το μοντέλο (intent, reply, workout).
- ChatResponse: ό,τι επιστρέφει το API. Τα sensitive, model_used και tools_called
  τα συμπληρώνει ο κώδικας, όχι το μοντέλο, για να μην μπορεί να τα «μαντέψει».
"""
from datetime import date as Date
from typing import Literal
from pydantic import BaseModel, Field

Intent = Literal["log_workout", "ask_exercise", "plan_next", "other"]


class ExerciseEntry(BaseModel):
    name: str = Field(description="Το όνομα της άσκησης στα αγγλικά, κανονικοποιημένο (π.χ. Squat, Bench Press, Push-up)")
    sets: int | None = Field(default=None, description="Αριθμός σετ ΜΟΝΟ αν γράφεται, αλλιώς null")
    reps: int | None = Field(default=None, description="Επαναλήψεις ανά σετ ΜΟΝΟ αν γράφονται, αλλιώς null")
    weight_kg: float | None = Field(default=None, description="Βάρος σε κιλά. null για ασκήσεις σωματικού βάρους ή αν δεν γράφεται")
    rpe: int | None = Field(default=None, ge=1, le=10, description="Δυσκολία 1-10 ΜΟΝΟ αν γράφεται, αλλιώς null")


class WorkoutLog(BaseModel):
    date: Date | None = Field(default=None, description="Ημερομηνία ΜΟΝΟ αν γράφεται ρητά, αλλιώς null")
    exercises: list[ExerciseEntry] = Field(default_factory=list)
    notes: str | None = Field(default=None, description="Σύντομες σημειώσεις του αθλητή, αλλιώς null")


class LLMAnswer(BaseModel):
    """Η δομημένη απάντηση που ζητάμε από το μοντέλο."""
    intent: Intent = Field(description="log_workout: καταγράφει προπόνηση · ask_exercise: ερώτηση για άσκηση · "
                                       "plan_next: θέλει πρόταση για την επόμενη προπόνηση · other: οτιδήποτε άλλο")
    reply: str = Field(description="Η απάντηση προς τον αθλητή, στα ελληνικά, σύντομη")
    workout: WorkoutLog | None = Field(default=None, description="Η προπόνηση ΜΟΝΟ αν το μήνυμα καταγράφει προπόνηση, αλλιώς null")


class ChatResponse(BaseModel):
    """Η απάντηση του POST /chat."""
    intent: Intent
    sensitive: bool
    model_used: Literal["local", "cloud"]
    reply: str
    tools_called: list[str] = Field(default_factory=list)
    workout: WorkoutLog | None = None


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000, examples=["Σήμερα έκανα squat 3x8 με 80 κιλά"])
