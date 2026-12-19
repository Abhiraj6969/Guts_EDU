"""Prepare every completed session report using recorded activities."""

from focus.notifications import EmailPayload, LocalExport
from focus.report_queue import ReportQueue
from app.education.assessment import Assessment, Classification
from app.education.skills import mastery


def assessment_summary(db, session):
    estimates = {}
    observations = {}
    review = []
    details = []
    touched = set()
    rows = db.execute(
        "SELECT session_id,value FROM session_activity WHERE kind='assessment' AND session_id<=? ORDER BY session_id,rowid",
        (session,),
    )
    for sid, raw in rows:
        result = Assessment.model_validate_json(raw)
        rubric = result.rubric
        skill = (rubric.subject_id, rubric.topic_id, rubric.skill_id)
        if result.mastery_eligible:
            estimates[skill] = mastery(
                result.classification == Classification.CORRECT, estimates.get(skill, 0.2)
            )
            observations[skill] = observations.get(skill, 0) + 1
        if sid == session:
            touched.add(skill)
            details.append(
                f"{rubric.topic_id} / {rubric.skill_id}: {result.classification.value.lower().replace('_', ' ')}."
            )
            if result.classification != Classification.CORRECT:
                review.append(rubric.question)
    levels = [
        f"{key[1]}/{key[2]}: {estimates[key]:.0%} estimated from {observations[key]} scored observation(s)."
        for key in sorted(touched)
        if key in estimates
    ]
    return [
        "Lesson assessment: " + (" ".join(details) or "No lesson answers recorded."),
        "Skill-specific estimates: " + (" ".join(levels) or "Insufficient scored evidence."),
        "Revision questions: " + (" ".join(dict.fromkeys(review)) or "None identified from lesson answers."),
    ]


class SessionReporter:
    def __init__(self, config, store):
        self.config, self.store = config, store
        self.queue = ReportQueue(store.db, config)

    def finish(self, profile, session_id, timer, topics, warnings, exited_early):
        if session_id is None:
            return None
        timer.sync()
        opened = list(dict.fromkeys(topics))
        minutes = timer.elapsed_seconds / 60
        with self.store.db.connection() as db:
            assessment = assessment_summary(db, session_id)
            activities = db.execute(
                "SELECT kind,value FROM session_activity WHERE session_id=?", (session_id,)
            ).fetchall()
            scores = [
                r[0]
                for r in db.execute("SELECT is_correct FROM quiz_attempts WHERE session_id=?", (session_id,))
            ]
        scores.extend(int(r["value"]) for r in activities if r["kind"] == "quiz")
        finished = [r["value"] for r in activities if r["kind"] == "completed"]
        remaining = [t for t in opened if t not in finished]
        accuracy = 100 * sum(scores) / len(scores) if scores else None
        status = "exited_early" if exited_early else "completed"
        body = "\n".join(
            [
                f"GUTS EDU study progress report for {profile.name}",
                "Session ended early." if exited_early else "Session finished.",
                f"Active study time: {minutes:.1f} of {timer.planned_seconds / 60:g} planned minutes.",
                *(
                    [
                        f"Session clock through report preparation: {timer.last - timer.started:.1f}s. "
                        + ", ".join(f"{k} {v:.1f}s" for k, v in timer.times.items())
                        + ".",
                        "State changes (seconds since session start): "
                        + ", ".join(f"{t:g} {s}" for t, s in timer.transitions),
                    ]
                    if timer.clock
                    else []
                ),
                "Topics opened: " + (", ".join(opened) or "None recorded."),
                "Completed lessons: " + (", ".join(finished) or "None recorded."),
                *assessment,
                f"Lesson lines narrated in full: {sum(r['kind'] == 'line' for r in activities)}.",
                f"Separate practice (outside lesson rubrics): {sum(scores)}/{len(scores)} correct ({accuracy:.1f}%)."
                if scores
                else "Separate practice: No answers recorded.",
                "Achievement: "
                + (
                    f"Completed {len(finished)} lesson(s)."
                    if finished
                    else f"Answered {sum(scores)} practice question(s) correctly."
                    if sum(scores)
                    else f"Recorded {minutes:.1f} minutes of study."
                ),
                "Remaining lessons: " + (", ".join(remaining) or "None recorded."),
                "Suggested next step: "
                + (
                    "Revisit the missed practice questions."
                    if scores and min(scores) == 0
                    else f"Continue {remaining[0]}."
                    if remaining
                    else "Try a recall question on the next study topic."
                ),
            ]
        )
        with self.store.db.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("INSERT OR IGNORE INTO session_reports VALUES (?,?)", (session_id, body)).rowcount:
                self.store.finish_session(
                    session_id, minutes, opened, accuracy or 0, warnings, status, connection=db
                )
            body = db.execute(
                "SELECT body FROM session_reports WHERE session_id=?", (session_id,)
            ).fetchone()[0]
        LocalExport(self.config.exports_dir).submit(EmailPayload("", "", "", body, f"session-{session_id}"))
        return body
