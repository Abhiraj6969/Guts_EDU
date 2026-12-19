import re

import pytest

from app.cognition.router import DynamicCognitiveRouter
from core.config import AppConfig
from focus.notifications import EmailPayload, GoogleMail, Retryable
from focus.session_reporter import SessionReporter
from focus.timer import StudyTimer
from storage.database import Database
from storage.learning_profile import LearningProfileStore


@pytest.fixture
def report(tmp_path):
    config = AppConfig(data_dir=tmp_path)
    store = LearningProfileStore(Database(config.db_path))
    session = store.create_session(20)
    timer = StudyTimer(20)
    timer.tick(120)
    reporter = SessionReporter(config, store)
    with store.db.connection() as db:
        db.executemany(
            "INSERT INTO session_activity VALUES (?,?,?,?)",
            [
                (session, "quiz", "1", "a"),
                (session, "quiz", "0", "b"),
                (session, "completed", "Waves", "c"),
                (session + 1, "quiz", "0", "a"),
            ],
        )
    body = reporter.finish(store.get_profile(), session, timer, ["Waves", "Optics"], 2, True)
    assert "1/2 correct (50.0%)" in body and "Remaining lessons: Optics" in body
    assert "2.0 of 20" in body and "early" in body and "Completed lessons: Waves" in body
    assert (config.exports_dir / f"session-{session}.txt").read_text(encoding="utf8") == body
    assert reporter.finish(store.get_profile(), session, StudyTimer(10), [], 0, False) == body
    with store.db.connection() as db:
        assert db.execute("SELECT count(*) FROM report_outbox").fetchone()[0] == 0
        assert (
            db.execute("SELECT status FROM study_sessions WHERE id=?", (session,)).fetchone()[0]
            == "exited_early"
        )
    return reporter.queue, session, body


def test_route():
    route = DynamicCognitiveRouter().route
    for question in ("Good morning, GUTS!", "Tell me a joke"):
        activation = route(question)
        assert activation.reply
        assert not any(
            (
                activation.memory,
                activation.math,
                activation.retrieval,
                activation.teaching,
                activation.planning,
            )
        )
    assert route("Simplify x+x").math
    assert not route("I'm feeling tired").teaching
    assert route("What did we discuss last time?").memory
    assert route("Compare light and sound").planning


def test_only_finished_narration_counts(tmp_path):
    from types import SimpleNamespace

    from core.orchestrator import GutsOrchestrator
    from education.line_by_line_tutor import LineByLineTutor

    config = AppConfig(data_dir=tmp_path)
    store = LearningProfileStore(Database(config.db_path))
    session = store.create_session(10)
    tutor = LineByLineTutor()
    tutor.load_notes_for_topic("Optics", "First line\nSecond line")
    desktop = SimpleNamespace(
        line_tutor=tutor, _session_ended=False, lesson_turn=2, session_id=session, db=store.db
    )
    GutsOrchestrator._record_narrated_line(desktop, 1)
    tutor.advance_line()
    for _ in range(2):
        GutsOrchestrator._record_narrated_line(desktop, 2)
    body = SessionReporter(config, store).finish(
        store.get_profile(), session, StudyTimer(10), ["Optics"], 0, True
    )
    assert "Lesson lines narrated in full: 1." in body
    assert "Completed lessons: None recorded." in body
    assert "Remaining lessons: Optics" in body


def authorize(report, monkeypatch):
    queue, session, body = report
    address = "guardian@example.org"
    sender = "student@example.org"
    sent = []
    monkeypatch.setattr(GoogleMail, "submit", lambda self, payload: sent.append(payload))
    with pytest.raises(ValueError):
        queue.approve(session, "gmail", sender, address, body)
    queue.challenge(address, "gmail", sender)
    code = re.search(r"\b[0-9]{8}\b", sent[0].body).group()
    assert not queue.verify("another@example.org", code)
    assert not queue.verify(address, "incorrect")
    assert queue.verify(address, code)
    with pytest.raises(ValueError):
        queue.approve(session, "gmail", sender, address, body + " extra")
    for _ in range(2):
        queue.approve(session, "gmail", sender, address, body)
    return queue


def test_report_submission(report, monkeypatch):
    queue = authorize(report, monkeypatch)
    submitted = []

    def submit(self, payload):
        submitted.append(payload)
        return "mock-receipt"

    monkeypatch.setattr(GoogleMail, "submit", submit)
    assert queue.process_one() == "submitted"
    assert queue.process_one() is None

    assert len(submitted) == 1
    with queue.db.connection() as db:
        assert tuple(db.execute("SELECT receipt,tries FROM report_outbox").fetchone()) == ("mock-receipt", 1)


@pytest.mark.parametrize("method", ["gmail", "smtp"])
def test_email_adapters_use_authorized_sender(monkeypatch, method):
    from unittest.mock import MagicMock

    from focus import notifications

    sender = "student@example.org"
    recipient = "guardian@example.org"
    payload = EmailPayload(sender, recipient, "Progress", "Reviewed body", "example")
    credentials = MagicMock(return_value="mock-token")
    monkeypatch.setattr(notifications, "access_token", credentials)
    if method == "gmail":
        import base64
        from email import message_from_bytes

        post = MagicMock()
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"id": "test-id"}
        monkeypatch.setattr(notifications.httpx, "post", post)
        assert GoogleMail(method).submit(payload) == "test-id"
        decoded = message_from_bytes(base64.urlsafe_b64decode(post.call_args.kwargs["json"]["raw"]))
        assert decoded["To"] == recipient and decoded["From"] == sender
        assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer mock-token"
    else:
        server = MagicMock()
        monkeypatch.setattr(notifications.smtplib, "SMTP_SSL", MagicMock(return_value=server))
        assert GoogleMail(method).submit(payload) == "<example@guts.local>"
        mechanism, challenge = server.auth.call_args.args
        assert mechanism == "XOAUTH2" and "Bearer mock-token" in challenge()
        assert server.send_message.call_args.args[0]["To"] == recipient
    credentials.assert_called_once_with(method, sender)


@pytest.mark.parametrize(
    "error,states",
    [(Retryable(), ["queued", "queued", "failed"]), (ValueError("unreadable receipt"), ["unknown"])],
)
def test_submission_failures(report, monkeypatch, error, states):
    queue = authorize(report, monkeypatch)

    def submit(self, payload):
        raise error

    monkeypatch.setattr(GoogleMail, "submit", submit)
    for state in states:
        assert queue.process_one() == state
        with queue.db.connection() as db:
            db.execute("UPDATE report_outbox SET next_try=0")
    assert queue.process_one() is None
