"""Keep follow-ups scoped to the active reviewed lesson."""

from dataclasses import dataclass
import re

from app.education.verified_lessons import NN


@dataclass(frozen=True)
class ClassificationExample:
    classes: tuple[str, ...]
    test_label: str
    training_ids: tuple[str, ...]
    test_id: str

    def explain(self):
        if self.test_label not in self.classes or self.test_id in self.training_ids:
            raise ValueError("Ordinary classification requires a fresh example of a learned class")
        return (f"Train on pictures labeled {' and '.join(self.classes)}, then "
                f"test on a new picture labeled {self.test_label} that was kept out of training.")


EXAMPLE = ClassificationExample(("cat", "dog"), "dog", ("cat-1", "dog-1"), "dog-2")
CONCEPTS = {c.skill: c for c in NN.concepts}
FOLLOW_UP = {"why", "how", "explain this", "give another example", "what does that mean",
             "make it easier", "i still do not understand", "explain in hindi", "show me where this appears in my notes"}


def select_skill(question):
    words = set(re.findall(r"[a-z]+", question.casefold()))
    if re.search(r"\b(?:memori[sz]\w*|overfit\w*)\b", question, re.I):
        return "generalization"
    if words & {"testing", "test", "heldout"}:
        return "testing"
    if words & {"bias", "biases", "offset"}:
        return "bias"
    if words & {"inputs", "input", "features", "feature", "pixels", "pixel"}:
        return "inputs"
    if words & {"training", "train", "loss", "optimization", "update", "updates"}:
        return "training"
    if words & {"weights", "weight"}:
        return "weights"
    if words & {"generalization", "generalize", "memorization"}:
        return "generalization"
    return None


def lesson_guidance(skill):
    concept = CONCEPTS[skill]
    extra = EXAMPLE.explain() if skill == "testing" else concept.example
    return f"\nUse this reviewed concept when relevant. {concept.definition} {concept.explanation} {extra}"


def definition_request(question, skills):
    """Only compose definitions when all content terms identify reviewed concepts."""
    words = re.findall(r"[\w]+", question.casefold())
    commands = {"explain", "define", "compare", "contrast", "describe", "difference", "differences", "what"}
    connectors = {"a", "an", "the", "please", "and", "with", "to", "between", "what", "is", "versus"}
    terms = {word for skill in skills for word in skill.split("-")}
    return (bool(commands.intersection(words)) and
            all(w in commands or w in connectors or w in terms or w in {"weight", "input", "biases"}
                for w in words))


def reviewed_reply(skill, question):
    """Resolve specific classroom misconceptions before any tokens reach narration."""
    text = question.casefold().strip(" .?!")
    words = set(re.findall(r"[a-z]+", text))
    if words & {"document", "notes", "page", "according", "source", "uploaded"}:
        return None
    if skill == "generalization" and re.search(r"\bmemori[sz]\w*\b", text) and words & {"always", "all", "every", "only", "just"}:
        return ("A neural network can memorize training examples, but it can also learn patterns that apply to new inputs. "
                "Compare its results on training data and unseen test data to check how well it generalizes.")
    if skill == "weights" and re.search(r"\bwhat (?:does|do) (?:the |a )?weights? do\b", text):
        return ("A weight multiplies its input before the bias is added. A negative weight reverses the sign of that contribution.")
    if skill == "bias":
        if text == "give another example":
            feature, weight, bias = 4, 3, -2
            contribution = feature * weight
            return (f"With input {feature} and weight {weight}, the weighted input is {contribution}. "
                    f"Adding a bias of {bias} shifts it to {contribution + bias} before activation.")
        if words & {"missing", "absent", "imperfect", "unavailable"} and words & {"input", "inputs", "data", "features", "feature", "values"}:
            return ("A bias is a trainable offset added to the weighted sum before activation and cannot reconstruct a missing input. "
                    "Handle missing inputs separately.")
    if skill == "training" and words & {"next", "every", "always", "guarantee"} and words & {"update", "updates", "prediction"}:
        return "A single update can make the next prediction worse. " + CONCEPTS["training"].definition
    if skill == "testing" and "example" in words and "training" in words:
        labels = re.search(r"\b(?:classifying|distinguishing) ([a-z]+) (?:and|from) ([a-z]+)(?= in |$|[.?])", text)
        if labels and labels[1] != labels[2]:
            return ClassificationExample(labels.groups(), labels[2], ("a1", "b1"), "b2").explain()
        if words & {"difference", "compare", "contrast"} and words & {"test", "testing"} and "short" in words:
            return "Training examples guide weight updates, while held-out test examples measure performance with fixed weights. " + EXAMPLE.explain()
    return None
