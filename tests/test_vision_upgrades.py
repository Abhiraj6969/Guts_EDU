"""Tests for Hinglish Roman-script rules, Smart Notes visuals, Focus Mode, and Parent Alerts."""

from types import SimpleNamespace

from app.cognition.classroom_v6 import Page
from app.cognition.guts_tutor import language_rule
from app.education.visual_notes import document
from core.personality import build_system_prompt
from focus.distraction_guard import DistractionGuard
from storage.learning_profile import StudentProfile
from ui.study_tools import send_parent_alert


def test_hinglish_enforces_roman_script_and_no_genz_slang():
    rule = language_rule("Hinglish")
    assert "English/Roman script ONLY" in rule
    assert "NEVER use Devanagari" in rule
    prompt = build_system_prompt(StudentProfile(name="Abhiraj", language="Hinglish"))
    assert "English/Roman script ONLY" in prompt


def test_smart_notes_renders_flowchart_and_web_image():
    page = Page(
        title="Biology · Photosynthesis",
        definition="Plants convert sunlight into chemical energy.",
        explanation="Chlorophyll absorbs light in leaves.",
        example="Sunlight + CO2 + Water -> Glucose + O2",
        mistake="Thinking plants only do photosynthesis at night.",
        question="What gas do plants release?",
        speech="",
        alternate="",
        status="Checked",
        flow="Sunlight -> Chlorophyll -> Glucose",
        image_url="data:image/png;base64,AAAA",
        image_credit="Openverse CC-BY",
    )
    html = document(page, "Detailed")
    assert "Visual Reference" in html
    assert "data:image/png;base64,AAAA" in html
    assert "Openverse CC-BY" in html
    assert "data:image/svg+xml;base64," in html


def test_distraction_guard_three_warnings_and_protected_windows():
    titles = iter(["YouTube - Funny Video", "YouTube - Funny Video", "YouTube - Funny Video", "GUTS EDU / Classroom"])
    guard = DistractionGuard(strict_mode=True, active_title_provider=lambda: next(titles, "GUTS EDU"))
    r1 = guard.check_once()
    r2 = guard.check_once()
    r3 = guard.check_once()
    r4 = guard.check_once()
    assert (r1.warning_count, r2.warning_count, r3.warning_count) == (1, 2, 3)
    assert not r4.is_distracted


def test_parent_alert_early_exit_and_completion(tmp_path):
    room = SimpleNamespace(
        engine=SimpleNamespace(
            profile=StudentProfile(name="Abhiraj", parent_email="", parent_phone=""),
            config=SimpleNamespace(exports_dir=tmp_path, twilio_account_sid="", twilio_auth_token="", twilio_from_number="", parent_email="", smtp_user=""),
        ),
        plan=SimpleNamespace(name="Abhiraj", subject="Physics", topic="Optics"),
        report_data={
            "introduced": ["Reflection", "Refraction"],
            "acknowledged": ["Reflection"],
            "focus_reminders": 4,
            "practice": "1 of 2 correct",
            "active_seconds": 900,
        },
    )
    status_early = send_parent_alert(room, exited_early=True)
    assert "local_file" in status_early
    early_file = tmp_path / "parent_alerts" / "parent_early_exit_Optics.txt"
    assert early_file.exists()
    content = early_file.read_text(encoding="utf-8")
    assert "EARLY" in content
    assert "Distraction Warnings: 4" in content

    status_done = send_parent_alert(room, exited_early=False)
    assert "local_file" in status_done
    done_file = tmp_path / "parent_alerts" / "parent_completed_Optics.txt"
    assert "COMPLETED" in done_file.read_text(encoding="utf-8")
