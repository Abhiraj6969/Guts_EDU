"""Calculate and describe named quantities while retaining their display order."""
from dataclasses import dataclass
import operator
from app.verification.quantities import verify


@dataclass(frozen=True)
class Formula:
    labels: tuple[str, str, str]
    hindi: tuple[str, str, str]
    operation: str
    units: tuple[str, str, str] = ("", "", "")

    def values(self, index):
        # Use distinct, small operands. Division examples have integral quotients.
        b = 2 + index % 4
        a = 5 + index % 7
        if self.operation == "÷":
            a *= b
        if self.operation == "+":
            a, b = a * 2, 1 - b
        fn = {"×": operator.mul, "÷": operator.floordiv, "+": operator.add}[self.operation]
        return a, b, fn(a, b)

    def render(self, index, language, selected=None):
        names = self.hindi if language == "Hindi" else self.labels
        raw = self.values(index)
        check = verify(raw[0], self.operation, raw[1], raw[2], tuple(u.strip() for u in self.units))
        if check.valid is not True:
            return "I couldn't verify this example. " + check.explanation
        values = [f"{value}{unit}" for value, unit in zip(raw, self.units)]
        a, b, result = values
        if selected is not None:
            value, name = values[selected], names[selected]
            if language == "Hindi":
                focus = f"यहाँ {value} {name} है।"
            elif language == "Hinglish":
                focus = f"Yahan {value} {name} hai."
            else:
                focus = f"{value} represents the {name}."
        else:
            focus = f"{names[0]} {self.operation} {names[1]} = {names[2]}."
        operand = f"({b})" if b.startswith("-") else b
        return f"{focus} {a} {self.operation} {operand} = {result}."


FORMULAS = {
    ("neural-networks", "weights"): Formula(("input", "weight", "weighted contribution"),
        ("इनपुट", "भार", "भारित योगदान"), "×"),
    ("neural-networks", "bias"): Formula(("weighted sum", "bias", "sum before activation"),
        ("भारित योग", "बायस", "सक्रियण से पहले का योग"), "+"),
    ("density", "density"): Formula(("mass", "volume", "density"),
        ("द्रव्यमान", "आयतन", "घनत्व"), "÷", (" g", " mL", " g/mL")),
}
