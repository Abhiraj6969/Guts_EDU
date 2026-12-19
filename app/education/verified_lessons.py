"""Reviewed introductory lessons. Notes, questions and flow labels share the same facts."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Concept:
    skill: str
    definition: str
    explanation: str
    example: str
    question: str
    alternatives: tuple[str, ...]
    partial: tuple[str, ...]
    misconceptions: tuple[str, ...]


def concept(skill, definition, explanation, example, question, answers, partial, wrong):
    return Concept(
        skill,
        definition,
        explanation,
        example,
        question,
        tuple(answers.split("|")),
        tuple(partial.split("|")),
        tuple(wrong.split("|")),
    )


@dataclass(frozen=True)
class SharedLessonSpecification:
    subject: str
    topic: str
    title: str
    concepts: tuple[Concept, ...]
    # Ordered (skill, procedure) references into this reviewed lesson.
    flow: tuple[tuple[str, str], ...]

    def notebook(self, source=""):
        pages = re.split(r"\n\s*\n(?=\[\d+\])", source)
        notes = []
        for c in self.concepts:
            note = {"line": c.definition, "explanation": c.explanation + " " + c.example, "check": c.question}
            note["example"] = c.example
            note["heading"] = c.skill.replace("-", " ").capitalize()
            for block in pages:
                header, _, body = block.partition("\n")
                if not re.match(r"^\[\d+\]", header):
                    continue
                if c.skill == "weighted-sum":
                    example = re.search(
                        r"\b(?:for )?input\s+(-?\d{1,6}),\s*weight\s+(-?\d{1,6})\s+and\s+bias\s+(-?\d{1,6}),\s*(?:the )?weighted sum is\s+(-?\d{1,12})(?![.\d]*\d)",
                        body,
                        re.I,
                    )
                    if example:
                        x, w, b, y = map(int, example.groups())
                        if x * w + b == y:
                            note["source"] = header
                            note["explanation"] += f" Worked example from {header}: {x} × {w} + ({b}) = {y}."
                            break
                if any(s.casefold() in body.casefold() for s in (c.definition, c.example)):
                    note["source"] = header
                    note["explanation"] += " " + header
                    break
            notes.append(note)
        skills = [c.skill for c in self.concepts]
        if len(skills) != len(set(skills)) or any(skill not in skills for skill, _ in self.flow):
            raise ValueError("Invalid curriculum references")
        return {
            "title": self.title,
            "clarification": "",
            "notes": notes,
            "flow": [step for _, step in self.flow],
            "spec_id": self.topic,
        }


NN = SharedLessonSpecification(
    "artificial intelligence",
    "neural-networks",
    "Introduction to artificial neural networks",
    (
        concept(
            "inputs",
            "An input is a number describing an example.",
            "In image classification, pixel brightness is an input feature. The target label names the class.",
            "A photograph's pixels are inputs and its label might be cat.",
            "What would be an example of an input in a neural network?",
            "pixel brightness|the brightness of a pixel in an image|the brightness of a pixel|a pixel's brightness|temperature in degrees|the temperature in degrees|a person's height|a pixel value",
            "a picture|an image|a pixel",
            "the predicted label|the prediction",
        ),
        concept(
            "weights",
            "A weight scales one input's contribution.",
            "Multiplying a feature by its weight changes the size and possibly the sign of its contribution.",
            "An input of 3 with weight 2 contributes 6.",
            "How does a weight affect the output of a neuron?",
            "it scales the input|it multiplies the input|it scales the input's contribution|a weight controls how much an input matters|it determines how much an input contributes",
            "training changes the weights to reduce errors on examples|it changes during training|it matters",
            "it adds a constant|it is the input",
        ),
        concept(
            "bias",
            "A bias is a trainable additive offset.",
            "It shifts the weighted sum before activation. Missing features require separate handling.",
            "Adding a bias of 1 changes 6 to 7.",
            "What does a bias add to the weighted inputs?",
            "a constant|a constant offset|an offset|an additive offset",
            "a number|something extra",
            "a multiplier|another weight",
        ),
        concept(
            "weighted-sum",
            "Combine the weighted inputs and add the bias.",
            "For one input, calculate input times weight plus bias before activation.",
            "For input 3, weight 2 and bias 1, 3 × 2 + 1 = 7.",
            "For input 3, weight 2 and bias 1, what is the value before activation?",
            "7|seven|3 times 2 plus 1 equals 7",
            "6 before adding the bias",
            "6|8|9",
        ),
        concept(
            "training",
            "Supervised training adjusts weights and biases to reduce training loss over time.",
            "Loss measures how the prediction compares with the target label. A single update can make the next prediction worse.",
            "For a cat image labeled cat, the loss depends on the model's predicted class probabilities.",
            "Which examples provide labels for supervised weight updates?",
            "training examples|the training set|training data|labeled training examples",
            "labeled examples|examples with labels",
            "test examples|the test set|held out test labels",
        ),
        concept(
            "testing",
            "Held-out test data evaluates the trained model.",
            "Freeze the model before final evaluation. Validation data may guide model selection before testing.",
            "A circle and square classifier can be tested on new drawings of circles and squares.",
            "What happens to the weights during final testing?",
            "they stay fixed|the weights stay fixed|they do not change|they remain unchanged|they are frozen",
            "the model is evaluated|we measure performance",
            "they are updated|they change|we train on test labels",
        ),
        concept(
            "generalization",
            "Generalization means performing well on unseen examples.",
            "Performance on training examples alone cannot establish generalization.",
            "Predicting correctly on a new image provides evidence.",
            "What does generalization mean?",
            "performing well on unseen examples|making accurate predictions on new data|doing well on new examples",
            "making predictions|learning patterns",
            "memorizing the training examples|memorizing every answer",
        ),
    ),
    (
        ("inputs", "Measure input features."),
        ("weights", "Multiply features by their weights."),
        ("weighted-sum", "Add the bias and apply the activation function."),
        ("training", "Compute loss against training labels and update weights and biases."),
        ("testing", "Use validation data for model selection, then freeze the selected model."),
        ("generalization", "Evaluate on held-out test examples without changing weights."),
    ),
)

OTHER = (
    (
        "mathematics",
        "fractions",
        "Fractions",
        "denominator",
        "A denominator counts equal parts of one whole.",
        "Equal size matters.",
        "In 3/4 the whole has four equal parts.",
        "What does the denominator count?",
        "equal parts in a whole|how many equal parts make a whole|equal parts of the whole",
        "parts|pieces",
        "selected parts|the numerator",
    ),
    (
        "computer networks",
        "dns",
        "Domain Name System",
        "dns",
        "DNS can resolve a host name to an IP address.",
        "An address record associates a name with an address.",
        "A browser can look up a server's IP address.",
        "What does a DNS address lookup return?",
        "an ip address|the server's ip address|an internet protocol address",
        "an address|a number",
        "a password|the web page",
    ),
    (
        "programming",
        "loops",
        "Programming loops",
        "loop",
        "A loop repeats a block of instructions.",
        "The same body can execute once per item.",
        "A loop can print each item in a list.",
        "What does a loop do?",
        "repeats instructions|it repeats a block of code|runs code repeatedly",
        "runs code|executes a block",
        "stores a password|it always runs exactly once",
    ),
    (
        "general science",
        "density",
        "Density",
        "density",
        "Density is mass divided by volume.",
        "It measures how much mass occupies each unit of volume.",
        "A 10 g sample occupying 2 mL has density 5 g/mL.",
        "How is density calculated?",
        "mass divided by volume|mass per unit volume|divide mass by volume",
        "using mass and volume|using mass",
        "volume divided by mass|mass times volume",
    ),
)
AI = SharedLessonSpecification(
    "computer science", "artificial-intelligence", "Artificial Intelligence",
    (
        concept("task", "Artificial intelligence includes systems that predict, reason or make decisions.",
                "Imagine sorting a fruit basket from photos. The task is to predict a fruit name for each photo. A system can follow rules or learn patterns from examples.",
                "A rule might check shape and colour. A red apple and a red tomato show why colour alone can fail.",
                "What should our fruit classifier predict?", "fruit name|the fruit name|type of fruit", "a fruit", "the colour"),
        concept("learning", "Machine learning is a branch of AI that learns patterns from data.",
                "Instead of listing every rule by hand, we give a learning algorithm examples. In supervised learning, a label tells it the intended answer.",
                "One training pair is a photo of a banana and the label banana.",
                "What is the label for a banana photo?", "banana|a banana", "fruit", "photo"),
        concept("features", "Features are properties of an example used to make a prediction.",
                "Compare a round yellow lemon with a long yellow banana. Shape helps distinguish them when colour alone cannot.",
                "A model can use width and height or learn useful features from pixels.",
                "Name a useful feature besides colour.", "shape|width|height|length", "size", "the correct label"),
        concept("evaluation", "Check a trained model on separate examples it did not learn from.",
                "Keep test photos out of training. Otherwise a model might remember those exact pictures and look stronger than it is on new ones.",
                "Train on banana and lemon photos. Test with different photos of bananas and lemons.",
                "Which photos should be used for testing?", "new photos|held out photos|unseen photos", "photos", "training photos"),
        concept("accuracy", "Accuracy is the fraction of predictions that are correct.",
                "Divide correct predictions by all tested examples. To express the fraction as a percentage, multiply by 100.",
                "Eight correct answers on ten photos give 8 / 10 = 0.8, or 80%. Check which fruits the model confused before deciding how to improve it.",
                "What percentage is eight correct out of ten?", "80%|80 percent|eighty percent", "0.8", "8%"),
    ),
    (("task","Choose a prediction task"), ("learning","Collect labeled examples"),
     ("features","Train with useful features"), ("evaluation","Test on fresh photos"),
     ("accuracy","Count correct predictions and inspect errors")),
)
SPECS = (NN, *(SharedLessonSpecification(s, t, title, (concept(*args),), ()) for s, t, title, *args in OTHER), AI)


def match_lesson(request):
    if re.fullmatch(r"(?:intro(?:duction)? to )?(?:artificial intelligence|ai)(?: for beginners)?", request.strip(" .?!"), re.I):
        return AI
    # A reviewed introduction can satisfy a topic title. Specific or advanced
    # requests still need their original source-grounded notebook generator.
    title = re.sub(
        r"\b(introduction to|for a first.time learner|for beginners|introductory|intro to|artificial|beginner|basics|chapter on|chapter|basic)\b",
        " ",
        request,
        flags=re.I,
    )
    title = " ".join(title.strip(" .:-").split())
    for spec, pattern in zip(
        SPECS[:-1],
        (
            r"\b(?:artificial )?neur(?:al|o) network(?:ing|s)?\b",
            r"\bfractions?\b",
            r"\b(?:dns|domain name system)\b",
            r"\b(?:programming loops?|for loops?)\b",
            r"\bdensity\b",
        ),
        strict=True,
    ):
        if re.fullmatch(pattern, title, re.I):
            return spec
    return None
