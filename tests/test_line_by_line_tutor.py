"""Unit tests for LineByLineTutor notes-first teaching workflow."""

from education.line_by_line_tutor import LineByLineTutor


def test_line_by_line_notes_first_and_advance():
    tutor = LineByLineTutor()
    lines = tutor.load_notes_for_topic(
        "OSI Model",
        "# OSI Model\n- Physical Layer handles bits.\n- Data Link Layer handles frames.",
    )
    assert len(lines) == 2
    assert tutor.state.current_line == "Physical Layer handles bits."
    assert "👉 1. Physical Layer handles bits." in tutor.format_numbered_notes()

    num, text, finished = tutor.advance_line()
    assert num == 2
    assert text == "Data Link Layer handles frames."
    assert not finished

    num2, text2, finished2 = tutor.advance_line()
    assert finished2 is True
