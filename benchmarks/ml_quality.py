"""Fixed reference probes, independent of network access and personal data."""

import base64
import json
from pathlib import Path
from xml.etree import ElementTree

from app.education.ml_assess import REVIEW, grade
from app.education.ml_course import LESSONS, MODULES, QUESTIONS, predict, segments
from app.education.ml_knowledge import lookup
from app.education.ml_visual import material, plot
from app.voice.teaching import plan

FACTS = """ML|patterns from data
learning types|rewards
preprocessing|training split
ml maths|uncertainty
linear regression|intercept
logistic regression|sigmoid
KNN|nearby
decision tree|leaf
random forest|variance
SVM|margin
naive bayes|conditional independence
k means|centroid
PCA|orthogonal
evaluation|held-out
overfitting|generalize poorly
feature engineering|raw observations
tuning|validation
ensemble|multiple models
ml in python|pipeline
ml project|baseline
dataset|observations
feature|input
label|target
algorithm|procedure
model|representation
training|parameters
testing|held-out
prediction|output
inference|fitted model
supervised learning|target labels
unsupervised learning|without target labels
reinforcement learning|rewards
classification|category
regression|numerical
test set|final evaluation
validation set|choose
data leakage|unavailable
accuracy|correct
precision|predicted positives
recall|actual positives
loss|cost
gradient descent|opposite
learning rate|size
intercept|zero
slope|per unit
extrapolation|outside
residual|minus
fit|parameters
predict|without retraining
fit vs predict|new inputs"""
ANSWERS = [
    (
        "it learns patterns from training examples",
        "data se",
        "not training data",
        "images",
        "maybe data",
        "test set",
    ),
    ("supervised learning", "ML", "not ML", "learning", "perhaps ML", "fixed rules"),
    ("the feature is study hours", "hours studied", "not hours", "time", "hours or marks", "score"),
    ("prediction is 80", "eighty marks", "not 80", "60 + 20", "maybe 80", "75"),
    ("model.fit(X, y)", "fit learns the parameters", "not fit", "training", "maybe fit", "LinearRegression"),
]
WRONG = [
    ("manual rules", "rules", "test data", "it thinks like a human"),
    ("calculator", "manual rules", "traditional programming", "rule based programming"),
    ("marks", "grades", "exam score", "label"),
    ("60", "70", "90", "100"),
    ("predict()", "score", "transform", "print"),
]


def checks():
    out = []

    def check(group, item, expected, actual):
        out.append(
            {
                "group": group,
                "item": item,
                "expected": expected,
                "actual": actual,
                "ok": expected.lower() in actual.lower() if group == "knowledge" else expected == actual,
            }
        )

    for row in FACTS.splitlines():
        term, expected = row.split("|")
        q = f"What is {term}?"
        check("knowledge", q, expected, lookup(q) or "")
    for unit, row in enumerate(ANSWERS, 1):
        for q, k in zip(
            row, ["correct", "correct", "incorrect", "partial", "uncertain", "incorrect"], strict=True
        ):
            check("assessment", [unit, q], k, grade(unit, q))
        for q in WRONG[unit - 1]:
            check(
                "correction",
                [unit, q],
                ["incorrect", True],
                [
                    grade(unit, q),
                    ("training examples", "labels guide", "input", "ten", "coefficients")[unit - 1]
                    in REVIEW[unit - 1].lower(),
                ],
            )
    for h, y in enumerate(range(20, 101, 10)):
        check("math", f"{h} hours", y, predict(h))
        dots = ElementTree.fromstring(base64.b64decode(plot(h).split(",")[1])).findall(".//{*}circle")
        check(
            "visual",
            h,
            [
                [91, 131, 5],
                [138, 116, 5],
                [185, 101, 5],
                [232, 86, 5],
                [279, 71, 5],
                [44 + 47 * h, 146 - 15 * h, 9],
            ],
            [[float(c.get(k)) for k in ("cx", "cy", "r")] for c in dots],
        )
    for i in range(11):
        q = f"10 × {i} = {10 * i}"
        check("math", q, f"10 times {i} equals {10 * i}", plan(q).text)
    for i in range(1, 8):
        rows = material(5, i, True).split("<tr>")[1:]
        check("visual", f"code {i}", [i], [j for j, r in enumerate(rows, 1) if "#ffd5e4" in r])
    for unit, label in [(2, "Spam classifier"), (2, "Calculator"), (3, "Inference"), (3, "Feature")]:
        check("visual", label, True, label in material(unit, 0, True))
    return out


def records():
    for i, r in enumerate(LESSONS, 1):
        for language, q in zip(
            ("English", "Hindi", "Hinglish"), (r.question, *QUESTIONS[i - 1]), strict=True
        ):
            steps = [
                {"type": "explanation" if j else "example", "content": s}
                for j, s in enumerate(segments(i, language))
            ]
            steps.append(
                {
                    "type": "assessment",
                    "question": q,
                    "expected_answer": ("training data", "supervised learning", "study hours", "80", "fit")[
                        i - 1
                    ],
                }
            )
            yield {
                "subject": "Machine Learning",
                "module": 1,
                "topic": MODULES[0],
                "subtopic": r.title,
                "difficulty": "beginner",
                "language": language,
                "definition": r.definition,
                "teaching_segments": steps,
                "misconceptions": [r.mistake],
                "speech": {"style": "conversational_teacher", "pace": "adaptive", "interruptible": True},
            }


if __name__ == "__main__":
    results = checks()
    for name, data in (("quality", results), ("reference", {"roadmap": MODULES, "lessons": list(records())})):
        Path(f"docs/test-runs/ml-{name}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
        )
    print(len(results), [r for r in results if not r["ok"]])
