"""Small constructive proof modules with independent symbolic checks."""

import re
from itertools import product

from app.cognition.classroom_v6 import Page


def proof_type(title):
    if re.fullmatch(
        r"(?:mathematical proofs?|(?:proof of )?pythagor(?:as['’]?|ean)(?: theorem)?)", title, re.I
    ):
        return "area"
    if re.fullmatch(
        r"(?:derivation in )?formal logic|disjunction(?: introduction| elimination)?", title, re.I
    ):
        return "logic"


def proof_page(kind):
    if kind == "logic":
        rows = list(product((False, True), repeat=2))
        if any(a and not (a or b) for a, b in rows):
            raise ValueError("Invalid introduction rule")
        table = "\n".join(f"{int(a)}    {int(b)}       {int(a or b)}" for a, b in rows)
        return Page(
            "Disjunction introduction and proof by cases",
            "From A you may conclude A ∨ B. This is disjunction introduction.",
            "Inclusive OR requires at least one true alternative. Inspect the rows where A is true. "
            "In each of them the conclusion is true, regardless of B. Elimination instead starts with "
            "A ∨ B and derives the same conclusion C in both cases A and B.",
            "A    B    A ∨ B\n"
            + table
            + "\nIf it rains, then it rains or it snows. No evidence of snow is required.",
            "A ∨ B alone does not establish A. The second row is a counterexample.",
            "What can you conclude from B alone about A ∨ B?",
            "A true hai toh OR statement true hai. B ka value jaanne ki zaroorat nahi.",
            "Socho entry ke liye ID card ya ticket chahiye. ID card mil gaya toh condition satisfy ho gayi.",
            "All four Boolean valuations checked",
            objective="Distinguish introduction from elimination.",
            prerequisite="True and false statements",
        )
    import sympy as sp

    a, b, c = sp.symbols("a b c", positive=True)
    if sp.expand((a + b) ** 2 - 4 * a * b / 2 - c**2) != a**2 + b**2 - c**2:
        raise ValueError("Area identity failed")
    return Page(
        "Proof by rearrangement",
        "In a right triangle with legs a, b and hypotenuse c, the square on the hypotenuse has area a² + b².",
        "Place four identical copies with their right angles in the corners of a square of side a+b. "
        "Each outer edge consists of one leg of each length. The four inward hypotenuses have equal length c. "
        "The two acute angles of a right triangle sum to 90°, so the remaining angle on each straight edge "
        "is 90°. The central region is therefore a square.",
        "Count the outer area in two ways.\n(a+b)² = 4(ab/2) + c²\n"
        "a² + 2ab + b² = 2ab + c²\nSubtract 2ab from both sides. This establishes a² + b² = c².\n"
        "For legs 3 and 4, c² = 9 + 16 = 25. The positive length is 5.",
        "An example can illustrate a theorem. A proof must cover arbitrary positive leg lengths.",
        "Why must the four interior angles of the central shape be right angles?",
        "Chaar triangles ko bade square ke corners mein rakho. Beech mein jo square bacha uski side c hai. Ab area do tareekon se gino.",
        "Paper se chaar same right triangles kaato. Outer square ke area mein se triangles ka area hatao. Bacha hua area c squared hai.",
        "SymPy area identity checked · geometric argument authored",
        objective="Prove a length relation by comparing areas.",
        prerequisite="Area of a triangle and a square",
    )
