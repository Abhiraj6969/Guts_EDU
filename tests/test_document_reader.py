"""Unit tests for DocumentReader notes and question bank parsing."""

from workspace.document_reader import DocumentReader


def test_parse_markdown_notes_and_questions(tmp_path):
    sample = tmp_path / "cn_notes.md"
    sample.write_text(
        "# Data Link Layer\n"
        "Frames and MAC addressing.\n\n"
        "# Network Layer\n"
        "IP routing.\n\n"
        "Q1. What does CRC stand for?\n"
        "Ans: Cyclic Redundancy Check\n",
        encoding="utf-8",
    )

    reader = DocumentReader()
    parsed = reader.parse_file(sample, material_type="question_bank")
    assert "Data Link Layer" in parsed.topics
    assert "Network Layer" in parsed.topics
    assert len(parsed.questions) == 1
    assert parsed.questions[0]["question"] == "What does CRC stand for?"
    assert parsed.questions[0]["answer"] == "Cyclic Redundancy Check"
