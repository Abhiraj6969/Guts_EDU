"""Unit tests for DistractionGuard 3-warning escalation."""

from focus.distraction_guard import DistractionGuard


def test_distraction_guard_three_warnings_and_strict_close():
    current_title = "Instagram Reels - Chrome"
    guard = DistractionGuard(
        strict_mode=True,
        active_title_provider=lambda: current_title,
    )
    closed_titles = []
    guard._minimize_window = lambda t: closed_titles.append(t) or True

    r1 = guard.check_once()
    assert r1.is_distracted and r1.action_taken == "warning_1"

    r2 = guard.check_once()
    assert r2.is_distracted and r2.action_taken == "warning_2"

    r3 = guard.check_once()
    assert r3.action_taken == "warning_3"
    assert closed_titles == []
    assert guard.check_once().action_taken == "minimized"
    assert closed_titles == ["Instagram Reels - Chrome"]


def test_distraction_guard_ignores_protected_windows():
    guard = DistractionGuard(
        strict_mode=True,
        active_title_provider=lambda: "GUTS EDU — Autonomous AI Teacher",
    )
    res = guard.check_once()
    assert not res.is_distracted
    assert res.action_taken == "none"
