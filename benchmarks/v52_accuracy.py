"""Score fixed, hand-labeled cases without asking the tutor to grade itself."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from app.education.assessment import Classification, QuestionAwareAssessmentEngine, normalize
from app.education.verified_lessons import SPECS


FIXTURE = Path(__file__).with_name("data").joinpath("assessment_v52.tsv")


def read_cases(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def run(evaluation=None):
    registry = {
        c.skill: (QuestionAwareAssessmentEngine(spec, "benchmark"), c.question)
        for spec in SPECS
        for c in spec.concepts
    }
    mistakes = []
    total = positives = false_accept = false_reject = evidence_errors = abstentions = 0
    path = evaluation or FIXTURE
    cases = read_cases(path)
    if not cases:
        raise ValueError("Evaluation is empty")
    if evaluation:
        seen = {(r["skill"], normalize(r["response"])) for r in read_cases(FIXTURE)}
        for row in cases:
            Classification(row["classification"])
            key = row["skill"], normalize(row["response"])
            if key in seen:
                raise ValueError("Duplicate or development case in evaluation")
            seen.add(key)
    for row in cases:
        engine, q = registry[row["skill"]]
        result = engine.assess(q, row["response"])
        total += 1
        positive = row["classification"] == "CORRECT"
        positives += positive
        false_accept += not positive and result.classification == "CORRECT"
        false_reject += positive and result.classification != "CORRECT"
        evidence_errors += any(span not in row["response"] for span in result.evidence)
        abstentions += result.uncertain
        if result.classification != row["classification"]:
            mistakes.append({**row, "prediction": result.classification})
    print(
        json.dumps(
            {
                "dataset": "separate labels, independence unverified" if evaluation else "development",
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "n": total,
                "exact_correct": total - len(mistakes),
                "correct_answers": positives,
                "false_accepts": false_accept,
                "correct_answers_without_full_credit": false_reject,
                "nonliteral_evidence": evidence_errors,
                "uncertain": abstentions,
                "mistakes": mistakes,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluation", type=Path, help="Separate TSV with skill, classification and response")
    run(parser.parse_args().evaluation)
