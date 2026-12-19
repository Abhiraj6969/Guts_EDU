"""Unit tests for StudyTimer."""

from focus.timer import StudyTimer


def test_study_timer_tick_and_break():
    timer = StudyTimer(planned_minutes=60, break_interval_minutes=40)
    snap1 = timer.tick(120)
    assert snap1.remaining_seconds == 3480
    assert snap1.formatted_remaining() == "58:00"
    assert not snap1.break_due

    # Advance to trigger 40-min break
    snap2 = timer.tick(2280)
    assert snap2.break_due is True
