"""Unit tests for AdaptiveLearningEngine and SQLite persistence."""

from education.adaptive_learning import AdaptiveLearningEngine
from storage.database import Database
from storage.learning_profile import LearningProfileStore


def test_adaptive_mastery_tracking(tmp_path):
    db = Database(tmp_path / "test.db")
    store = LearningProfileStore(db)
    engine = AdaptiveLearningEngine(store)

    r1 = engine.record_answer(None, "Hamming Code", "Q1", "wrong", "right", False)
    assert r1["mastery_pct"] == 0.0
    assert r1["recommendation"] == "re_explain_simpler"

    r2 = engine.record_answer(None, "Hamming Code", "Q2", "right", "right", True)
    assert r2["mastery_pct"] == 50.0
    assert r2["recommendation"] == "practice_more"
    assert "Hamming Code" in engine.get_weak_topics()
