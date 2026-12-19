"""Exact checks for a single numerical assertion with optional classroom units."""
from dataclasses import dataclass
from fractions import Fraction
import re


# mass and volume exponents, conversion to grams and millilitres
UNITS = {
    "": (0, 0, 1), "g": (1, 0, 1), "kg": (1, 0, 1000),
    "mL": (0, 1, 1), "L": (0, 1, 1000), "cm³": (0, 1, 1),
    "g/mL": (1, -1, 1), "g/cm³": (1, -1, 1),
    "kg/L": (1, -1, 1), "kg/m³": (1, -1, Fraction(1, 1000)),
    "g/L": (1, -1, Fraction(1, 1000)),
}
VALUE = r"([+-]?[0-9]{1,12}(?:\.[0-9]{1,8})?)\s*([a-zA-Z³]+(?:/[a-zA-Z³]+)?)?"
CLAIM = re.compile(r"(?i:(?:is|check|verify)\s+)?" + VALUE + r"\s*([+*/×÷-])\s*" +
                   VALUE + r"\s*=\s*" + VALUE + r"(?i:\s+(?:correct|right))?[?.]?")


@dataclass(frozen=True)
class Check:
    valid: bool | None
    explanation: str


def verify(a, op, b, result, units):
    if any(unit not in UNITS for unit in units):
        return Check(None, "I cannot verify this unit conversion.")
    (m, v, s), (n, w, t), (p, q, u) = (UNITS[unit] for unit in units)
    left, right = Fraction(a) * s, Fraction(b) * t
    if op in ("+", "-"):
        if (m, v) != (n, w):
            return Check(False, "Addition and subtraction require compatible units.")
        dims = m, v
        value = left + right if op == "+" else left - right
    elif op in ("/", "÷"):
        if not right:
            return Check(False, "Division by zero is undefined.")
        dims, value = (m-n, v-w), left / right
    elif op in ("*", "×"):
        dims, value = (m+n, v+w), left * right
    else:
        return Check(None, "I cannot verify this operation.")
    if dims != (p, q):
        return Check(False, "The result has incompatible units.")
    expected = value / u
    valid = expected == Fraction(result)
    prefix = "Correct." if valid else "The equality is incorrect."
    return Check(valid, f"{prefix} The exact result is {expected} {units[2]}".rstrip() + ".")


def check_claim(question):
    if len(question) > 180 or "=" not in question:
        return None
    text = re.sub(r"\s+(?:correct|right)[?.]?$", "", question.strip(), flags=re.I)
    match = CLAIM.fullmatch(text)
    if match:
        a, ua, op, b, ub, result, ur = match.groups("")
        if any(unit.casefold() in {"x", "y", "z"} for unit in (ua, ub, ur)):
            return None
        return verify(a, op, b, result, (ua, ub, ur))
