from random import Random
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import main
from app.cognition.classroom_v6 import Session
from app.education.ml_course import pages
from storage.database import Database
from storage.learning_profile import LearningProfileStore
from ui import study_tools


def test_profiles(tmp_path, monkeypatch):
    monkeypatch.setattr(main.config, "data_dir", tmp_path)
    account = ["first"]
    main.app.dependency_overrides[main.account] = lambda: account[0]
    try:
        client = TestClient(main.app)
        profile = dict(
            name="Learner",
            level="Grade 11",
            institution="Demo School",
            subject="Math",
            chapter="Limits",
            language="Hindi",
        )
        route = "/api/v1/profile"
        assert client.put(route, json=profile).json() == profile
        assert client.put(route, json={**profile, "name": "  "}).status_code == 422
        account[0] = "second"
        assert client.get(route).json() is None
        account[0] = "first"
        assert client.get(route).json() == profile
        assert client.delete(route).is_success
        assert client.get(route).json() is None
    finally:
        main.app.dependency_overrides.pop(main.account, None)


def test_personal_revision(tmp_path):
    store = LearningProfileStore(Database(tmp_path / "test.db"))
    person = store.get_profile()
    person.institution = "Demo School"
    store.save_profile(person)
    assert store.get_profile().institution == "Demo School"
    plan = Session("Demo", "Beginner", "Science", "Machine learning")
    room = SimpleNamespace(plan=plan, engine=SimpleNamespace(store=store))
    lesson = pages(plan)
    study_tools.history(room, (lesson[3].title, False))
    recent = study_tools.history(room)
    assert list(study_tools.deck(lesson, recent, Random(42)))[0][0] == lesson[3]
    plan.institution = "Another school"
    assert not study_tools.history(room)
    assert "page 4" in study_tools.recall_card(lesson, 0, "predict marks from study hours")
    assert not study_tools.recall_card(lesson, 1, "hello")
    assert not list(study_tools.deck(lesson[:1], {}))
    for p, options in study_tools.deck(lesson, {}):
        assert options.count(p.definition) == 1 and len(options) == len(set(options))


def test_guardian_privacy():
    plan = Session("Not shared", "Beginner", "Science", "Waves", institution="Private school")
    room = SimpleNamespace(
        plan=plan,
        pages=[1],
        review_results=[{"topic": "Amplitude", "correct": False}],
        report_data=dict(
            active_seconds=30,
            introduced=["Waves"],
            acknowledged=["Waves"],
            focus_reminders=1,
            questions=["Private question"],
        ),
    )
    text = study_tools.guardian_text(room)
    assert "0 of 1" in text and "Amplitude" in text
    assert "Not shared" not in text and "Private" not in text
