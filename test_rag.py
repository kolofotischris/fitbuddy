"""Δοκιμές του RAG χωρίς μοντέλο και χωρίς Ollama (κόστος 0). Τα embeddings είναι ψεύτικα.

Χρήση:  pytest -v test_rag.py
"""
import json
import pytest
import fitbuddy
import rag
from eval_retrieval import CASES, position
from schemas import Extraction, LLMAnswer, Reply


def fake_embed(texts):
    """Απλό διάνυσμα από λέξεις: αρκεί για να ελέγξουμε τον κώδικα, όχι την ποιότητα."""
    vectors = []
    for text in texts:
        v = [0.0] * 64
        for w in rag.words(text):
            v[sum(ord(c) for c in w) % 64] += 1
        vectors.append(v)
    return vectors


@pytest.fixture(autouse=True)
def no_models(tmp_path, monkeypatch):
    monkeypatch.setenv("FITBUDDY_RAG_DB", str(tmp_path / "db"))
    monkeypatch.setattr(rag, "embed", fake_embed)


# --- έγγραφα και κομμάτια ---

def test_there_are_10_to_15_documents_with_unique_chunks():
    chunks = rag.load_all()
    ids = [c["id"] for c in chunks]
    assert 10 <= len({c["source"] for c in chunks}) <= 15
    assert len(ids) == len(set(ids))


def test_long_text_is_cut_at_sentences_with_overlap():
    text = " ".join(f"Πρόταση νούμερο {i}." for i in range(20))
    pieces = rag.chunk_text(text, size=100, overlap=30)
    assert len(pieces) > 1
    assert all(len(p) <= 100 and p.endswith(".") for p in pieces)
    assert pieces[1].split(". ")[0] in pieces[0]


def test_every_rag_case_points_to_a_real_chunk():
    everything = [(0, c) for c in rag.load_all()]
    for case in CASES:
        assert position(everything, case) > 0, case["question"]


# --- αναζήτηση ---

def test_bm25_finds_exact_term():
    chunks = rag.load_all()
    index = rag.build_index(chunks, fake_embed([c["text"] for c in chunks]))
    assert rag.search(index, "RPE", "bm25", 1)[0][1]["source"] == "rpe.md"
    assert len(rag.search(index, "RPE", "hybrid", 4)) == 4


def test_db_fills_itself_and_ingest_does_not_duplicate():
    first = len(rag.load_index()["chunks"])          # κενή βάση: γεμίζει μόνη της
    rag.ingest()
    assert len(rag.load_index()["chunks"]) == first == len(rag.load_all())


# --- σύνδεση με τον agent ---

def test_docs_question_calls_the_tool(monkeypatch):
    monkeypatch.setattr(rag, "search_docs", lambda q: [{"source": "rpe.md", "place": "RPE", "text": q}])
    facts, called, _ = fitbuddy.run_tools(Extraction(intent="ask_exercise", docs_question="Τι σημαίνει RPE;"))
    assert "search_docs" in called
    assert facts["documents"][0]["source"] == "rpe.md"
    json.dumps(facts, ensure_ascii=False)


def test_other_messages_do_not_search_documents(monkeypatch):
    monkeypatch.setattr(rag, "search_docs", lambda q: pytest.fail("δεν έπρεπε να ψάξει στα έγγραφα"))
    _, called, _ = fitbuddy.run_tools(Extraction(intent="ask_exercise", target="deadlift"))
    assert "search_docs" not in called


def test_invented_source_is_dropped(monkeypatch):
    monkeypatch.setattr(rag, "search_docs", lambda q: [{"source": "rpe.md", "place": "RPE", "text": "..."}])
    monkeypatch.setattr(fitbuddy, "check_sensitive", lambda m: (False, ""))
    answers = [Extraction(intent="ask_exercise", docs_question="RPE;"), Reply(reply="...", sources=["rpe.md", "fake.md"])]
    monkeypatch.setattr(fitbuddy, "ask_structured", lambda *args: (answers.pop(0), 0, 0))
    response, _, _ = fitbuddy.chat("Τι σημαίνει RPE;")
    assert response.sources == ["rpe.md"]


def test_sensitive_message_never_reaches_rag(monkeypatch):
    monkeypatch.setattr(rag, "search_docs", lambda q: pytest.fail("ευαίσθητο μήνυμα στο RAG"))
    monkeypatch.setattr(fitbuddy, "ask_structured", lambda *args: (LLMAnswer(intent="other", reply="Δες γιατρό."), 0, 0))
    response, _, _ = fitbuddy.chat("Πονάει το γόνατό μου, πώς κάνω σωστά squat;")
    assert response.model_used == "local" and response.sources == [] and response.tools_called == []
