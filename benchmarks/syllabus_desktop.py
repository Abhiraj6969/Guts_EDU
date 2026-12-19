"""Real desktop clicks using a temporary student store. No personal text in traces."""

import asyncio
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import main
from app.core.trace import trace
from ui.classroom_v6 import Classroom


def run(folder, cases):
    folder.mkdir(exist_ok=False)
    original = Classroom.show
    failures = []
    results = []

    def launch(w):
        original(w)
        w.tts.set_muted(True)

        async def exercise():
            try:
                for case in cases:
                    start = time.perf_counter()
                    stages = {}
                    trace.set((start, stages))

                    def record(event, *, case=case, start=start, **values):
                        with (folder / "events.jsonl").open("a", encoding="utf8") as out:
                            print(
                                json.dumps(
                                    dict(
                                        case=case,
                                        event=event,
                                        t=round(time.perf_counter() - start, 3),
                                        **values,
                                    )
                                ),
                                file=out,
                            )

                    try:
                        data, expected = spec(case)
                        (w.folder / "last.json").write_text(json.dumps(data), encoding="utf8")
                        w.load()
                        if case == "F":
                            import pymupdf

                            path = w.folder / "sample.pdf"
                            with pymupdf.open() as doc:
                                doc.new_page().insert_text((50, 55), data["syllabus"])
                                doc.save(path)
                            with patch(
                                "ui.classroom_v6.QFileDialog.getOpenFileName", return_value=(str(path), "PDF")
                            ):
                                w.import_file()
                                await w.work
                            data["syllabus"] = w.syllabus.toPlainText()
                        assert w.subject.text() == data["subject"] and w.topic.text() == data["topic"]
                        w.create.click()
                        raw = data["syllabus"]
                        record(
                            "click",
                            screen=w.stack.currentIndex(),
                            length=len(raw),
                            digest=hashlib.sha256(raw.encode()).hexdigest(),
                        )
                        assert w.stack.currentIndex() == 1
                        samples = []
                        checked = 0
                        text = ""
                        last = time.perf_counter()
                        gaps = []
                        while not w.work.done():
                            await asyncio.sleep(0.1)
                            now = time.perf_counter()
                            gaps.append(now - last)
                            last = now
                            content = w.book.toPlainText()
                            if content != text:
                                samples.append(len(content))
                                text = content
                            if len(w.completed) > checked:
                                checked = len(w.completed)
                                record(
                                    "section",
                                    checked=checked,
                                    pages=len(w.pages),
                                    preview=w.pages[-1].definition[:135],
                                )
                            if len(gaps) == 2:
                                w.resize(1020, 765)
                            if len(gaps) % 150 == 0:
                                record("progress", changes=len(samples), checked=len(w.completed))
                        await w.work
                        record(
                            "result",
                            state=w.generation_state,
                            status=w.time_label.text() if w.phase != "Review" else "ready",
                            count=len(w.pages),
                            checked=len(w.completed),
                            changes=len(samples),
                            max_gap=max(gaps, default=0),
                            provider="token" in stages,
                        )
                        if case == "before":
                            assert "Use one short syllabus heading" in w.time_label.text()
                            assert "queue" not in stages
                            results.append(case)
                            continue
                        assert w.generation_state == "READY" and not w.seen and w.begin.isEnabled()
                        plan = json.loads(w.path.with_suffix(".json").read_text(encoding="utf8"))["plan"]
                        assert plan["syllabus"] == raw
                        assert all(plan[k] == v for k, v in data.items() if k != "structured_syllabus")
                        units = plan["structured_syllabus"]
                        if case not in ("A", "H"):
                            assert len(units) == len(expected), (len(units), len(expected))
                        labels = " ".join(str(unit) for unit in units).casefold()
                        for item in expected:
                            assert item.casefold() in labels, item
                        if case in ("I", "J"):
                            assert w.later
                        record("coverage", units=len(units), deferred=len(w.later), expected=len(expected))
                        if case.startswith("V"):
                            from PySide6.QtWidgets import QFileDialog

                            from app.education.visual_notes import choose

                            path = Path(tmp) / "notes.html"
                            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
                                w.export()
                            exported = path.read_text(encoding="utf8")
                            if os.getenv("GUTS_STUDIO") == "1" and case in {
                                "VM",
                                "VP",
                                "VA",
                                "VC",
                                "VE",
                                "VF",
                                "VU",
                            }:
                                (folder / (case + ".html")).write_text(exported, encoding="utf8")
                            visuals = [(i, choose(page)) for i, page in enumerate(w.pages) if choose(page)]
                            for i, v in visuals:
                                assert v.caption in exported
                            record(
                                "visuals",
                                kinds=[v.kind for _, v in visuals],
                                graphs=sum(bool(p.graph) for p in w.pages),
                                html=len(exported),
                            )
                            if visuals:
                                w.contents.setCurrentRow(visuals[0][0])
                            w.resize(1180, 900)
                            await asyncio.sleep(0.25)
                            w.grab().save(str(folder / (case + "-notebook.png")))
                            w.contents.setCurrentRow(0)
                        if case in ("J", "B", "H", "C"):
                            w.grab().save(str(folder / (case + "-notebook.png")))
                        w.begin.click()
                        async with asyncio.timeout(80):
                            while w.phase != "Waiting":
                                await asyncio.sleep(0.1)
                        assert w.index == 0 and not w.ack
                        if case == "VJ":
                            w.grab().save(str(folder / "VJ-teaching.png"))
                            for msg in ["No", "No", "what is", "consent?"]:
                                w.query.setText(msg)
                                w.submit()
                                async with asyncio.timeout(60):
                                    while w.phase != "Waiting":
                                        await asyncio.sleep(0.1)
                                assert w.index == 0 and not w.ack
                            assert w.questions[-1] == "what is consent?"
                            record("dialogue", transcript=w.log.toPlainText()[-1450:], joined=w.questions[-1])
                        w.query.setText("Yes")
                        w.submit()
                        assert w.ack == {0}
                        if case == "VJ":
                            assert w.index == 1
                            w.toggle()
                            assert w.phase == "Paused"
                            w.toggle()
                            async with asyncio.timeout(60):
                                while w.phase != "Waiting":
                                    await asyncio.sleep(0.1)
                            w.query.setText("Yes")
                            w.submit()
                            assert w.ack == {0, 1}
                            record("resume", index=w.index)
                            record("followup", transcript=w.log.toPlainText()[-720:], error=w.raw.text())
                        if w.stack.currentIndex() == 1:
                            w.finish()
                        record(
                            "teaching",
                            acknowledged=len(w.ack),
                            cleanup_pending=bool(w.work and not w.work.done() and w.work.cancelling()),
                        )
                        if case == "I":
                            assert w.continue_plan.isVisible()
                            w.continue_plan.click()
                            await w.work
                            assert w.generation_state == "READY" and w.plan.session_number == 2
                            assert w.plan.syllabus == raw and "Chain rule" in w.completed
                            record("next session", checked=len(w.completed))
                            w.finish()
                        results.append(case)
                    except Exception as exc:  # noqa: BLE001 - record failures and continue the matrix
                        import traceback

                        record(
                            "failed",
                            exception=type(exc).__name__,
                            line=traceback.extract_tb(exc.__traceback__)[-1].lineno,
                        )
                        failures.append(case)
                    finally:
                        w.cancel()
                        w.dashboard()
            finally:
                w.close()

        asyncio.get_event_loop().create_task(exercise())

    with (
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,
        patch.dict(os.environ, GUTS_DATA_DIR=tmp),
        patch.object(Classroom, "show", launch),
    ):
        main.main()
    assert not failures and len(results) == len(cases), (failures, results)


def spec(case):
    if case == "VJ":
        saved = json.loads(Path("data/classroom/last.json").read_text(encoding="utf8"))
        raw = saved["syllabus"] or saved["topic"]
        saved.update(
            subject="Cyber Security", topic="Introduction to Cyber Security and Cyber Ethics", syllabus=raw
        )
        saved.pop("structured_syllabus", None)
        assert len(raw.split(",")) == 27
        return saved, [t.strip() for t in raw.split(",")]
    if case in ("before", "J"):
        saved = json.loads(Path("data/classroom/last.json").read_text(encoding="utf8"))
        return saved, [t.strip() for t in saved["syllabus"].split(",")]
    subject = "Mathematics"
    topic = "Differentiation"
    minutes = 15
    raw = ""
    if case.startswith("V"):
        subject, topic = {
            "VM": ("Mathematics", "Differentiation"),
            "VA": ("Artificial Intelligence", "Artificial Intelligence"),
            "VP": ("Python", "Python"),
            "VN": ("Computer Networking", "Packet switching"),
            "VF": ("Physics", "Uniform motion"),
            "VC": ("Cyber Security", "CIA triad"),
            "VE": ("Economics", "Supply and demand"),
            "VU": ("Earth science", "Glaciology"),
        }[case]
        raw = "Chain rule" if case == "VM" else topic
        expected = [raw]
    elif case == "A":
        subject, topic = "Cyber Security", "Introduction to Cyber Security and Cyber Ethics"
        expected = [topic]
    elif case == "B":
        subject, topic = "Economics", "Markets"
        raw = (
            "Students will explore how the price of fruit changes when supply falls after a storm. "
            "Learners will compare demand and supply curves to explain changes in equilibrium. "
            "Students will relate these observations to price elasticity and household budgets."
        )
        expected = ["fruit", "equilibrium", "household budgets"]
    elif case == "C":
        subject, topic = "Cyber Security", "Introduction to Cyber Security and Cyber Ethics"
        raw = (
            "Introduction to Cyber Security and Cyber Ethics, importance of cyber security, CIA triad, "
            "common online threats, digital privacy, ethical responsibilities and safe internet practices."
        )
        expected = [
            "Introduction",
            "importance",
            "CIA triad",
            "common online threats",
            "digital privacy",
            "ethical responsibilities",
            "safe internet practices",
        ]
    elif case == "D":
        subject, topic = "Physics", "Motion"
        raw = "1. Module I: Linear motion\n1.1 Velocity\n1.2 Acceleration\n2. Module II: Circular motion"
        expected = ["Linear motion", "Velocity", "Acceleration", "Circular motion"]
    elif case == "E":
        raw = "• Derivatives\n    ◦ Product rule\n    ◦ Chain rule\n• Applications"
        expected = ["Derivatives", "Product rule", "Chain rule", "Applications"]
    elif case == "F":
        raw = "Limits; Derivatives\nFirst principles"
        expected = ["Limits", "Derivatives", "First principles"]
    elif case == "G":
        raw = "  \tLimits  ; \t  Derivatives    \n    •  Chain    rule \n"
        expected = ["Limits", "Derivatives", "Chain rule"]
    elif case == "H":
        subject, topic = "Earth science", "Glaciology"
        expected = [topic]
    elif case == "I":
        expected = ["Limits", "Derivatives", "Chain rule", "Applications"] + [
            f"Polynomial example {i}" for i in range(1, 1001)
        ]
        raw = ", ".join(expected)
    else:
        raise ValueError(case)
    return {
        "name": "Abhiraj",
        "level": "University",
        "subject": subject,
        "topic": topic,
        "minutes": minutes,
        "notes": "English",
        "teaching": "English",
        "mode": "Detailed",
        "syllabus": raw,
    }, expected


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2:])
