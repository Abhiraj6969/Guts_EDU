"""Local, learner-controlled practice, notebook retrieval and focus assistance."""

import hashlib
import json
import random
import re
import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from focus.distraction_guard import DistractionGuard


def course_id(plan):
    fields = (plan.name, plan.institution, plan.level, plan.subject, plan.topic)
    return hashlib.sha256(json.dumps([x.strip().casefold() for x in fields]).encode()).hexdigest()


def recall_card(pages, index, text):
    """Retrieve one other relevant concept, keeping student answers out of reference text."""

    def words(s):
        return {w for w in re.findall(r"[\w\u0900-\u097f]+", s.casefold()) if len(w) > 2} - {
            "what",
            "the",
            "and",
            "this",
            "that",
            "how",
            "why",
            "explain",
            "does",
            "with",
            "for",
            "from",
            "kya",
            "hai",
            "mein",
            "about",
            "can",
            "you",
            "tell",
            "please",
            "क्या",
            "है",
        }

    query = words(text)
    best = 0
    ref = ""
    for i, p in enumerate(pages):
        if i == index:
            continue
        title = p.title.rsplit(" · ", 1)[-1]
        score = 3 * len(words(title) & query) + len(words(p.definition) & query)
        if score >= 2 and score > best:
            best = score
            ref = f" Related notebook page {i + 1} ({title[:90]}) — {p.definition[:320]}"
    return ref


def history(room, attempt=None):
    with room.engine.store.db.connection() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS classroom_checks(course TEXT,topic TEXT,correct INTEGER,answered TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        key = course_id(room.plan)
        if attempt:
            db.execute("INSERT INTO classroom_checks(course,topic,correct) VALUES(?,?,?)", (key, *attempt))
        rows = db.execute(
            "SELECT topic,correct FROM classroom_checks WHERE course=? ORDER BY rowid DESC LIMIT 200", (key,)
        ).fetchall()
    recent = {}
    for title, correct in rows:
        recent.setdefault(title, bool(correct))
    return recent


def reset(room):
    room.tabs.show()
    room.focus_cover.hide()
    if hasattr(room.tts, "synthesizer"):
        factor = {"Slower": 0.85, "Natural": 1.0, "Faster": 1.12}[room.plan.delivery_speed]
        room.tts.synthesizer.rate = min(2, max(0.5, room.base_pace * factor))
    room.focus_guard = DistractionGuard(strict_mode=False)
    room.focus_due = 0
    room.review_results = []
    room.session_file = None
    room.report_data = None
    room.focus_notice.clear()
    try:
        room.prior_checks = history(room)
    except sqlite3.Error:
        room.prior_checks = {}
        room.focus_notice.setText("Previous practice is unavailable.")


def check_focus(room, now):
    if not room.focus_opt.isChecked() or room.started is None or now < room.focus_due:
        return
    room.focus_due = now + 8
    result = room.focus_guard.check_once()
    if not result.is_distracted:
        room.focus_notice.clear()
        return
    lang = getattr(getattr(room, "plan", None), "teaching", "Hinglish")
    if result.warning_count >= 3:
        room.focus_guard.minimize_all_except_guts()
        room.showMaximized()
        room.raise_()
        room.activateWindow()
        room.tabs.show()
        room.focus_cover.hide()
        msg = {
            "Hinglish": "3 warnings ho gayi! Maine saari distracting windows minimize kar di hain. Chalo topic continue karte hain.",
            "Hindi": "3 चेतावनियाँ हो गईं! मैंने सभी ध्यान भटकाने वाली विंडो मिनिमाइज़ कर दी हैं। चलिए विषय जारी रखते हैं।",
        }.get(lang, "3 warnings reached! I minimized distracting windows so we can continue your lesson.")
        room.focus_notice.setText(msg)
        if hasattr(room, "say"):
            room.say(msg)
        room.focus_guard.warning_count = 0
    else:
        msg = {
            "Hinglish": f"Focus Warning {result.warning_count}/3: '{result.window_title[:40]}' band karo aur padhai par dhyan do!",
            "Hindi": f"फोकस चेतावनी {result.warning_count}/3: कृपया पढ़ाई पर ध्यान दें!",
        }.get(lang, f"Focus warning {result.warning_count} of 3: Close distractions and return to your lesson.")
        room.focus_notice.setText(msg)
        if hasattr(room, "say"):
            room.say(msg)
        from PySide6.QtWidgets import QApplication

        QApplication.alert(room, 4000)


def send_parent_alert(room, exited_early: bool) -> str:
    """Build and dispatch parent notification (local export, email/Gmail, SMS/WhatsApp) on early exit or completion."""
    import re as _re
    import urllib.parse
    from pathlib import Path

    profile = room.engine.profile
    config = room.engine.config
    r = room.report_data or {}
    studied = ", ".join(r.get("introduced") or []) or "No topics started"
    completed = ", ".join(r.get("acknowledged") or []) or "None yet"
    distractions = r.get("focus_reminders", 0)
    quiz_summary = r.get("practice", "No quiz answers recorded")
    active_min = round(r.get("active_seconds", 0) / 60, 1)

    status_line = (
        f"ALERT: {room.plan.name} ended the study session EARLY before completing all topics."
        if exited_early
        else f"COMPLETED: {room.plan.name} completed the full study session successfully!"
    )
    message = "\n".join([
        "GUTS EDU — Parent Progress & Focus Report",
        status_line,
        f"Subject / Topic: {room.plan.subject} — {room.plan.topic}",
        f"Active Study Time: {active_min} min",
        f"Topics Studied: {studied}",
        f"Topics Understood: {completed}",
        f"Quiz Performance: {quiz_summary}",
        f"Distraction Warnings: {distractions}",
    ])

    dispatched = []
    # 1. Always save local parent report file
    try:
        alerts_dir = Path(config.exports_dir) / "parent_alerts"
        alerts_dir.mkdir(parents=True, exist_ok=True)
        fname = f"parent_{'early_exit' if exited_early else 'completed'}_{room.plan.topic[:30]}.txt"
        fname = _re.sub(r"[^A-Za-z0-9_.-]+", "_", fname)
        (alerts_dir / fname).write_text(message, encoding="utf-8")
        dispatched.append("local_file")
    except OSError:
        pass

    # 2. Email / Gmail via SMTP or GoogleMail if configured
    parent_email = (getattr(profile, "parent_email", "") or getattr(config, "parent_email", "")).strip()
    if parent_email:
        try:
            from focus.notifications import EmailPayload, GoogleMail
            sender = (getattr(profile, "smtp_user", "") or getattr(config, "smtp_user", "")).strip()
            if sender:
                provider = getattr(profile, "email_provider", "gmail") or "gmail"
                GoogleMail(provider).submit(
                    EmailPayload(sender, parent_email, f"GUTS EDU: {room.plan.name} Session Update", message, f"alert-{id(room)}")
                )
                dispatched.append("email")
        except Exception:
            pass

    # 3. Twilio SMS / WhatsApp if configured, otherwise WhatsApp Web link in GUI mode
    parent_phone = (getattr(profile, "parent_phone", "") or "").strip()
    if parent_phone:
        digits = _re.sub(r"\D", "", parent_phone)
        sid = getattr(config, "twilio_account_sid", "")
        tok = getattr(config, "twilio_auth_token", "")
        frm = getattr(config, "twilio_from_number", "")
        if sid and tok and frm:
            try:
                import httpx
                httpx.post(
                    f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                    auth=(sid, tok),
                    data={"From": frm, "To": parent_phone, "Body": message},
                    timeout=5,
                )
                dispatched.append("sms_twilio")
            except Exception:
                pass
        elif digits:
            from PySide6.QtWidgets import QApplication
            if QApplication.instance() and QApplication.instance().platformName() != "offscreen":
                try:
                    import webbrowser
                    url = f"https://wa.me/{digits}?text={urllib.parse.quote(message)}"
                    webbrowser.open(url)
                    dispatched.append("whatsapp_web")
                except Exception:
                    pass

    return ", ".join(dispatched) or "saved_locally"


def deck(pages, prior, rng=None):
    rng = rng or random.SystemRandom()
    unique = {}
    for p in pages:
        unique.setdefault(p.definition.strip().casefold(), p)
    bank = list(unique.values())
    rng.shuffle(bank)
    bank.sort(key=lambda p: prior.get(p.title) is not False)
    for page in bank[:5]:
        distractors = [p.definition for p in bank if p is not page and p.title != page.title]
        if not distractors:
            continue
        options = [page.definition, *rng.sample(distractors, min(3, len(distractors)))]
        rng.shuffle(options)
        yield page, options


def summary(results):
    return (
        f"{sum(r['correct'] for r in results)} of {len(results)} correct"
        if results
        else "No answers recorded"
    )


def refresh_report(room):
    r = room.report_data
    r["practice"] = summary(room.review_results)
    if hasattr(room, "metrics"):
        minutes, seconds = divmod(int(r["active_seconds"]), 60)
        room.metrics[0].setText(f"{minutes} min {seconds:02d} s")
        room.metrics[1].setText(f"{len(r['acknowledged'])} / {len(room.pages)}")
        answers = room.review_results
        correct = sum(bool(a["correct"]) for a in answers)
        room.metrics[2].setText(f"{correct} / {len(answers)}" if answers else "Not taken")
    lines = [
        f"Study report   ·   {room.plan.name}   /   {room.plan.topic}",
        f"Active study   {r['active_seconds']:.1f} s     ·     Preparation   {r['preparation_seconds']:.1f} s",
        "Revision quiz   " + r["practice"],
    ]
    lines.extend(("✓   " if a["correct"] else "Review   ") + a["topic"] for a in room.review_results)
    lines += [
        "Oral checks   " + (", ".join(r.get("assessment_evidence", [])) or "None recorded"),
        "Focus reminders   " + str(r["focus_reminders"]),
    ]
    for k in (
        "introduced",
        "acknowledged",
        "skipped",
        "questions",
        "revisit",
        "remaining",
        "suggested_later",
    ):
        lines.append(k.replace("_", " ").title() + "   " + (", ".join(r[k]) or "—"))
    for k in (
        "planned_seconds",
        "teaching_seconds",
        "interaction_seconds",
        "paused_seconds",
        "break_seconds",
    ):
        lines.append(k.replace("_", " ").title() + f"   {r[k]:.1f}")
    room.summary.setPlainText("\n\n".join(lines))


def guardian_text(room):
    r = room.report_data
    latest = {a["topic"]: a["correct"] for a in room.review_results}
    missed = [title for title, correct in latest.items() if not correct]
    return "\n".join(
        [
            "GUTS EDU  |  Study progress",
            room.plan.subject + " / " + room.plan.topic,
            f"Active study time   {round(r['active_seconds'])} seconds",
            f"Pages introduced   {len(r['introduced'])} of {len(room.pages)}",
            f"Pages acknowledged   {len(r['acknowledged'])}",
            "Revision answers   " + summary(room.review_results),
            "Focus reminders   " + str(r["focus_reminders"]),
            "Review next   "
            + (", ".join(missed or r["revisit"] or r["remaining"]) or "Try independent practice"),
            "Page acknowledgement alone does not demonstrate mastery.",
        ]
    )


def guardian(room):
    view = QDialog(room)
    view.setWindowTitle("Guardian report preview")
    layout = QVBoxLayout(view)
    body = QPlainTextEdit()
    body.setPlainText(guardian_text(room))
    layout.addWidget(body)
    save = QPushButton("Save text or email draft")
    layout.addWidget(save)

    def export():
        from pathlib import Path

        path, _ = QFileDialog.getSaveFileName(
            view, "Guardian report", "Study progress", "Text (*.txt);;Email draft (*.eml)"
        )
        if path:
            try:
                if path.lower().endswith(".eml"):
                    from email.message import EmailMessage

                    draft = EmailMessage()
                    draft["Subject"] = "Study progress from GUTS EDU"
                    draft["X-Unsent"] = "1"
                    draft.set_content(body.toPlainText())
                    Path(path).write_bytes(draft.as_bytes())
                else:
                    Path(path).write_text(body.toPlainText(), encoding="utf8")
            except OSError as exc:
                save.setText(str(exc))
                return
            view.accept()

    save.clicked.connect(export)
    view.resize(640, 420)
    view.exec()


def practice(room):
    if not room.pages or room.phase not in ("Review", "Finished", "Waiting", "Paused", "Break"):
        return
    if room.phase == "Waiting":
        room.toggle()
    dialog = QDialog(room)
    dialog.setWindowTitle("Quick revision and quiz")
    dialog.resize(710, 485)
    area = QVBoxLayout(dialog)
    status = QLabel()
    status.setTextFormat(Qt.PlainText)
    area.addWidget(status)
    body = QPlainTextEdit()
    body.setReadOnly(True)
    area.addWidget(body)
    choice = QComboBox()
    area.addWidget(choice)
    choice.hide()
    action = QPushButton("Start quiz")
    area.addWidget(action)
    cards = list(deck(room.pages, room.prior_checks))
    ordered = sorted(room.pages, key=lambda p: room.prior_checks.get(p.title) is not False)
    body.setPlainText(
        "\n\n".join(
            ("Revisit   " if room.prior_checks.get(p.title) is False else "")
            + p.title
            + "\n"
            + p.definition
            + "\n"
            + p.question
            for p in ordered
        )
    )
    status.setText("Recall each idea, then check the definition. Earlier misses appear first.")
    if not cards:
        status.setText("Use the recall question below. Matching needs two distinct definitions.")
        action.setText("Done")
    i = 0
    results = []

    def advance():
        nonlocal i
        if i == len(cards):
            dialog.accept()
            return
        p, options = cards[i]
        if choice.isHidden():
            status.setText(f"Question {i + 1} of {len(cards)}   ·   Match the concept to its key idea")
            body.setPlainText(p.title + "\n\n" + "\n\n".join(f"{j}. {s}" for j, s in enumerate(options, 1)))
            choice.clear()
            choice.addItems(["Choose an answer", *[str(j + 1) for j in range(len(options))]])
            choice.show()
            action.setText("Check answer")
            return
        if choice.currentIndex() == 0:
            status.setText("Choose a numbered answer first.")
            return
        correct = options[choice.currentIndex() - 1] == p.definition
        row = {"topic": p.title, "correct": correct}
        results.append(row)
        room.review_results.append(row)
        choice.hide()
        status.setText(("Correct" if correct else "Review this concept") + "   ·   " + summary(results))
        body.setPlainText("\n\n".join(filter(None, [p.definition, p.explanation, p.example, p.question])))
        i += 1
        action.setText("Done" if i == len(cards) else "Next question")
        try:
            room.prior_checks = history(room, (p.title, correct))
            if room.session_file:
                from ui.classroom_v6 import save_json

                room.report_data["revision_answers"] = room.review_results
                room.report_data["practice"] = summary(room.review_results)
                save_json(room.session_file, room.report_data)
        except (sqlite3.Error, OSError):
            status.setText(status.text() + "   ·   Progress could not be saved.")

    action.clicked.connect(advance)
    dialog.exec()
    if results and room.report_data:
        refresh_report(room)
