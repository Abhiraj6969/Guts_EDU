"""Unit tests for CompactMemoryBrain compression and tiny footprint."""

from storage.database import Database
from storage.memory import CompactMemoryBrain


def test_compact_memory_compresses_old_turns(tmp_path):
    db = Database(tmp_path / "mem.db")
    brain = CompactMemoryBrain(db, max_raw_turns=6)

    for i in range(10):
        brain.remember("user", f"Question {i} about OSI model")
        brain.remember("guts", f"Answer {i} explaining layer {i}")

    ctx = brain.build_memory_context()
    assert "Past Memory Digest:" in ctx
    assert "Recent Chat:" in ctx
    assert len(ctx) < 3500


def test_archive_reopens_with_exact_turns(tmp_path):
    path = tmp_path / "kb.db"
    brain = CompactMemoryBrain(Database(path), max_raw_turns=6)
    turns = []
    for i in range(50):
        role = "user" if i % 2 == 0 else "guts"
        message = f"Line {i}: " + ("paragraph with  spaces\n" * 26) + chr(0x0915)
        if i == 3:
            message = "Remember the heliopause? " + message
        brain.remember(role, message)
        turns.append([role, message])
    reopened = CompactMemoryBrain(Database(path))
    assert list(reopened.history()) == turns
    assert "heliopause" in reopened.build_memory_context("heliopause")
    with reopened.db.connection() as conn:
        size = conn.execute("SELECT SUM(length(turns)) FROM conversation_archive").fetchone()[0]
        assert size < sum(len(text.encode()) for _, text in turns) // 2
