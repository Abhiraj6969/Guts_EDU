"""Interactive reference lesson attached to both desktop presentations."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QWidget

from app.education.ml_assess import HINTS, RETRY, REVIEW, grade
from app.education.ml_course import LESSONS, QUESTIONS, predict, segments
from app.education.visual_notes import document


class Experiment(QWidget):
    def __init__(self, room, browser):
        super().__init__()
        self.browser = browser
        self.room = room
        self.page = None
        layout = QHBoxLayout(self)
        layout.addWidget(QLabel("Study hours"))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setAccessibleName("Study hours for illustrative linear model")
        self.slider.setRange(0, 8)
        self.slider.setValue(6)
        self.label = QLabel()
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.label)
        self.slider.valueChanged.connect(self.change)
        self.hide()

    def show_page(self, page):
        self.page = page if page.ml_unit == 4 else None
        self.setVisible(bool(self.page))
        if self.page:
            self.change(self.slider.value())

    def change(self, h):
        if not self.page:
            return
        self.label.setText(f"{h} h    /    {predict(h)} marks    ·    illustrative")
        scroll = self.browser.verticalScrollBar()
        y = scroll.value()
        self.browser.setHtml(
            document(self.page, self.room.plan.mode, slide=self.browser is self.room.slide, focus=h + 1)
        )
        scroll.setValue(y)


def install(room):
    room.ml_book = Experiment(room, room.book)
    room.notes_layout.insertWidget(1, room.ml_book)
    room.ml_slide = Experiment(room, room.slide)
    room.slide.parentWidget().layout().insertWidget(1, room.ml_slide)
    reset(room)


def reset(room):
    room.ml_scores = []
    room.ml_language = None
    room.ml_position = None
    for widget in (room.ml_slide, room.ml_book):
        widget.page = None
        widget.hide()
        widget.slider.setValue(6)


def teach(room, page, start=0):
    language = room.ml_language or room.plan.teaching
    lines = segments(page.ml_unit, language)
    stamp = room.epoch
    room.phase = "Explaining"

    def deliver(i):
        if stamp != room.epoch or room.started is None:
            return
        if i == len(lines):
            room.ml_position = None
            room.phase = "Waiting"
            room.refresh()
            question = (
                page.question
                if language == "English"
                else QUESTIONS[page.ml_unit - 1][int(language == "Hinglish")]
            )
            from ui.slide_lesson import check
            if getattr(room, "walkthrough", None):
                room.walkthrough.complete = True
            room.say(check(page, language, question))
            return
        room.ml_position = (room.index, i)
        if page.ml_unit == 5:
            room.slide.setHtml(document(page, room.plan.mode, slide=True, focus=i + 1))
        if page.ml_unit == 4:
            room.ml_slide.slider.setValue(5 if i == 0 else 6)

        def finished():
            if room.tts.muted:
                deliver(i + 1)
            else:
                QTimer.singleShot(700 if i + 1 == len(lines) else 350, lambda: deliver(i + 1))

        if page.ml_unit == 5:
            from app.education.ml_course import CODE
            if i < len(CODE):
                def explain_line():
                    if room.epoch == stamp and room.started is not None:
                        room.say(lines[i], finished)
                room.say(CODE[i], explain_line)
                return
        room.say(lines[i], finished)

    deliver(start)


WINS = (
    (
        "The training examples supply the patterns.",
        "मॉडल ने उदाहरणों से पैटर्न सीखे।",
        "Training data से ही patterns मिले।",
    ),
    (
        "Labels guide supervised learning.",
        "सही उत्तर वाले उदाहरणों से सीखना ही पर्यवेक्षित शिक्षण है।",
        "Labels की मदद से ही supervised learning होती है।",
    ),
    (
        "Study hours are the input. Marks are the target.",
        "घंटे पहले से पता हैं। अंकों का अनुमान लगाना है।",
        "Hours input हैं और marks target हैं।",
    ),
    ("Six tens plus twenty gives eighty.", "छह बार दस और बीस मिलाकर अस्सी हुए।", "छह घंटे पर अस्सी marks मिले।"),
    (
        "Fit learns the line. Predict uses it.",
        "फ़िट ने रेखा सीखी और प्रेडिक्ट ने उसका इस्तेमाल किया।",
        "Fit ने line सीखी और Predict ने उसे इस्तेमाल किया।",
    ),
)
ANALOGIES = (
    "सेब और नाशपाती की नाम वाली तस्वीरें दिखाएँ, तो भी सीखने के लिए उदाहरण ही मिले।",
    "सोचो कि हम पुराने ईमेल पर स्पैम या सही का निशान लगाते हैं। ये निशान ही सही उत्तर हैं।",
    "जैसे दूरी का अंदाज़ा लगाने के लिए समय बताते हैं, वैसे ही यहाँ पढ़ाई के घंटे बताते हैं।",
    "पाँच घंटे पर सत्तर थे। एक और घंटे के लिए बस दस और जोड़ो।",
    "पहले रसोई में विधि सीखते हो, फिर उससे खाना बनाते हो। फ़िट सीखता है और प्रेडिक्ट उस सीख को लगाता है।",
)


def handle(room, page, q):
    language = room.ml_language or room.plan.teaching
    unit = page.ml_unit
    english = language == "English"
    if q in ("explain in hindi", "hindi mein", "explain in english", "explain in hinglish", "हिंदी में"):
        room.ml_language = "English" if "english" in q else "Hinglish" if "hinglish" in q else "Hindi"
        room.present()
        return True
    if q in ("skip this topic", "skip topic"):
        room.move(1)
        return True
    if q in ("show code", "show me the code"):
        from html import escape

        from app.education.ml_course import CODE

        room.cancel()
        room.phase = "Waiting"
        room.log.append("<pre>" + escape("\n".join(CODE)) + "</pre>")
        room.say(REVIEW[4] if english else HINTS[4])
        return True
    if q in ("resume", "continue explanation", "resume explanation"):
        room.present()
        return True
    if q.startswith(("what ", "define ", "explain ", "tell me ", "difference ", "please explain ")):
        from app.education.ml_knowledge import lookup

        fact = lookup(q)
        if fact and english:
            room.cancel()
            room.phase = "Waiting"
            room.questions.append(q)
            room.say(fact + " " + page.question)
            return True
    if q in (
        "give another example",
        "another example",
        "ek aur example",
        "explain again",
        "no",
        "nahi",
        "नहीं",
        "i am confused",
        "i'm confused",
        "i am stuck",
        "samajh nahi aaya",
        "समझ नहीं आया",
        "mujhe samajh nahi aaya",
    ):
        room.again()
        return True
    if room.phase != "Waiting":
        return False
    if q in ("why", "why is that", "kyun", "kyu", "क्यों", "kaise", "कैसे"):
        room.cancel()
        room.phase = "Waiting"
        room.questions.append(q)
        reason = REVIEW[unit - 1] if english else HINTS[unit - 1]
        question = LESSONS[unit - 1].retry if english else RETRY[unit - 1]
        room.say(reason + " " + question, delivery="focused")
        return True
    if unit == 4 and q in ("explain this", "why this value", "explain this graph"):
        h = room.ml_slide.slider.value()
        room.cancel()
        room.phase = "Waiting"
        room.say(
            f"Start with twenty and add ten for each of the {h} hours. That gives {predict(h)}."
            if english
            else f"बीस से शुरू करके {h} बार दस जोड़ो। इससे {predict(h)} मिलते हैं।"
        )
        return True
    kind = grade(unit, q)
    if kind == "uncertain" and not (
        q.startswith(
            ("my answer", "maybe", "i think", "not sure", "i don't know", "i do not know", "pata nahi")
        )
        or q in ("unknown", "no idea", "unsure", "uncertain")
    ):
        return False
    room.cancel()
    room.phase = "Waiting"
    previous = [s["result"] for s in room.ml_scores if s["topic"] == page.title]
    room.ml_scores.append({"topic": page.title, "answer": q, "result": kind})
    if kind == "correct":
        room.revise.discard(room.index)
        recovered = bool(previous and previous[-1] != "correct")
        lead = (
            ("You've got it now. " if recovered else "Correct. ")
            if english
            else ("अब सही पकड़ा। " if recovered else "सही जवाब। ")
        )
        room.say(
            lead
            + WINS[unit - 1][("English", "Hindi", "Hinglish").index(language)]
            + (" Say next when you're ready." if english else " तैयार हों तो आगे चलें।"),
            delivery="bright",
        )
    else:
        room.revise.add(room.index)
        pre = {
            "partial": "You have part of it.",
            "incorrect": "Let's check that.",
            "uncertain": "Let's try it another way.",
        }[kind]
        repeat = bool(previous and previous[-1] != "correct")
        hint = (
            (LESSONS[unit - 1].alternate if repeat else REVIEW[unit - 1])
            if english
            else (ANALOGIES if repeat else HINTS)[unit - 1]
        )
        room.say(
            pre + " " + hint + " " + LESSONS[unit - 1].retry if english else hint + " " + RETRY[unit - 1],
            delivery="patient",
        )
    return True
