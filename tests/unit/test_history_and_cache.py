from app.cognition.facts import VERSION, definition
from app.cognition.notebook import excerpt_notebook
from app.verification.math import calculate
from storage.database import Database
from storage.memory import CompactMemoryBrain


def test_edit_delete_and_clear_archived_history(tmp_path):
    memory = CompactMemoryBrain(Database(tmp_path / "student.db"), max_raw_turns=2)
    for i in range(7):
        memory.remember("user", f"Line {i}")
    assert memory.turn_count() == 7
    assert memory.change_turn(0, ("user", "Line 0"), "Corrected")
    assert not memory.change_turn(0, ("user", "Line 0"), "Old edit")
    assert memory.read_turn(0) == ("user", "Corrected")
    assert memory.change_turn(1, memory.read_turn(1), None)
    assert memory.change_turn(5, memory.read_turn(5), None)
    assert [text for _, text in memory.history()] == ["Corrected", "Line 2", "Line 3", "Line 4", "Line 5"]
    memory.clear_history()
    assert not list(memory.history())


def test_checked_equivalence_and_source_version():
    assert definition("Define density") == definition("What is density?")
    assert definition("Define density", version=VERSION + 1) is None
    assert definition("Define density", curriculum="custom") is None
    assert calculate("2x + 3 = 11") == "x = 4"
    book = excerpt_notebook("Waves", "[1] Lab / page 3\nWaves carry energy.", "English")
    assert book["notes"][0]["line"] == "Waves carry energy."
    assert "page 3" in book["notes"][0]["explanation"]
