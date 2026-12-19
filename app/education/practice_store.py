"""Shared adaptive practice and review history for desktop and API sessions."""

import re
from uuid import uuid4

from fsrs import Card, Rating, Scheduler

from app.education.curriculum import lesson_plan
from app.education.skills import GRAPH, mastery, practice


class AlreadyAnswered(ValueError):
    pass


def new_quiz(db, skill):
    last = db.execute(
        "SELECT estimate FROM quizzes WHERE skill=? AND correct IS NOT NULL ORDER BY reviewed DESC LIMIT 1",
        (skill,),
    ).fetchone()
    question, solution = practice(skill, last[0] if last else 0.2)
    key = str(uuid4())
    db.execute(
        "INSERT INTO quizzes(id,skill,question,solution) VALUES (?,?,?,?)",
        (key, skill, question, solution),
    )
    return {"quiz_id": key, "question": question}


def assess(db, quiz_id, answer):
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT * FROM quizzes WHERE id=?", (str(quiz_id),)).fetchone()
    if not row:
        raise KeyError("Unknown quiz")
    if row["response"] is not None:
        if answer != row["response"]:
            raise AlreadyAnswered("Quiz already submitted")
        return {"correct": bool(row["correct"]), "mastery": row["estimate"]}
    numeric = (
        re.sub(r"^x\s*=\s*", "", answer.strip(), flags=re.I)
        if row["skill"] == "linear equations"
        else answer.strip()
    )
    correct = bool(re.fullmatch(r"[+-]?\d{1,8}", numeric)) and int(numeric) == int(row["solution"])
    skill = row["skill"]
    prior = db.execute(
        "SELECT estimate FROM quizzes WHERE skill=? AND correct IS NOT NULL ORDER BY reviewed DESC LIMIT 1",
        (skill,),
    ).fetchone()
    estimate = mastery(correct, prior[0] if prior else 0.2)
    db.execute(
        "UPDATE quizzes SET response=?,correct=?,estimate=?,reviewed=(SELECT coalesce(max(reviewed),0)+1 FROM quizzes) WHERE id=?",
        (answer, correct, estimate, row["id"]),
    )
    old = db.execute("SELECT card FROM reviews WHERE skill=?", (skill,)).fetchone()
    card, _ = Scheduler().review_card(
        Card.from_json(old[0]) if old else Card(), Rating.Good if correct else Rating.Again
    )
    db.execute("INSERT OR REPLACE INTO reviews VALUES (?,?)", (skill, card.to_json()))
    return {"correct": correct, "mastery": estimate}


def progress_report(db):
    rows = db.execute("SELECT skill, estimate FROM quizzes WHERE reviewed IS NOT NULL ORDER BY reviewed")
    estimates = {r[0]: r[1] for r in rows}
    preferences = dict(db.execute("SELECT skill,enabled FROM review_settings"))
    return [
        {
            "skill": skill,
            "lesson_plan": lesson_plan(skill, estimates),
            "mastery": estimates[skill],
            "revision_due": Card.from_json(card).due if preferences.get(skill, True) else None,
            "reminders_enabled": bool(preferences.get(skill, True)),
            "prerequisites": list(GRAPH.predecessors(skill)) if estimates[skill] < 0.5 else [],
        }
        for skill, card in db.execute("SELECT * FROM reviews")
    ]


def change_review(db, skill, enabled, due=None):
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT card FROM reviews WHERE skill=?", (skill,)).fetchone()
    if not row:
        raise KeyError("Review not found")
    if due is not None:
        card = Card.from_json(row[0])
        card.due = due
        db.execute("UPDATE reviews SET card=? WHERE skill=?", (card.to_json(), skill))
    db.execute("INSERT OR REPLACE INTO review_settings VALUES (?,?)", (skill, int(enabled)))


PRACTICE_SCHEMA = """
CREATE TABLE IF NOT EXISTS review_settings(skill TEXT PRIMARY KEY,enabled INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS quizzes(id TEXT PRIMARY KEY, skill TEXT, question TEXT, solution TEXT, response TEXT, correct INTEGER, estimate REAL, reviewed INTEGER);
CREATE TABLE IF NOT EXISTS reviews(skill TEXT PRIMARY KEY, card TEXT);
"""
