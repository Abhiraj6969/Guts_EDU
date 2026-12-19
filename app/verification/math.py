"""Bounded exact arithmetic and single-variable polynomial verification."""

import ast
import re
from functools import lru_cache

import sympy as sp

from app.verification.operations import operation

x = sp.Symbol("x", real=True)


def expression(source):
    if len(source) > 120 or not re.fullmatch(r"[0-9x+*/^(). -]+", source):
        raise ValueError
    source = re.sub(r"(?<=\d)(?=x|\()|(?<=\))(?=x|\()", "*", source)
    tree = ast.parse(source.replace("^", "**").strip(), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 48:
        raise ValueError

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return sp.Rational(str(node.value))
        if isinstance(node, ast.Name) and node.id == "x":
            return x
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            value = visit(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if not isinstance(node, ast.BinOp):
            raise ValueError
        a, b = visit(node.left), visit(node.right)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if isinstance(node.op, ast.Div) and b.is_number and b != 0:
            return a / b
        if (
            isinstance(node.op, ast.Pow)
            and isinstance(b, sp.Integer)
            and 0 <= b <= 8
            and not isinstance(node.left, ast.BinOp)
        ):
            return a**b
        raise ValueError

    return visit(tree.body)


def calculate(question):
    query = re.sub(r"^(?:what is|calculate|simplify|solve)\s+", "", question.strip().lower()).rstrip(" ?")
    query = query.translate(str.maketrans({"\u00d7": "*", "\u00f7": "/", "\u2212": "-"}))
    if not re.fullmatch(r"[a-z0-9\s=+*/^(),.\[\]>-]{1,250}", query):
        return None
    # Only mathematical tokens may enter the shared deterministic cache.
    words = set(re.findall(r"[a-z]+", query))
    if words.difference(
        {
            "x",
            "differentiate",
            "derivative",
            "of",
            "integrate",
            "limit",
            "as",
            "approaches",
            "determinant",
            "transpose",
            "dot",
            "cross",
            "probability",
        }
    ):
        return None
    return _verified_math(query)


@lru_cache(maxsize=256)
def _verified_math(query):
    try:
        special = operation(query, expression, x)
        if special is not None:
            return special
        if "=" in query:
            left, right = map(expression, query.split("="))
            polynomial = sp.Poly(left - right, x)
            if 1 <= polynomial.degree() <= 2:
                roots = [
                    v for v in sp.solve(polynomial.as_expr(), x) if (left - right).subs(x, v).simplify() == 0
                ]
                return "x = " + ", ".join(map(str, roots)) if roots else "No real solution."
            return None
        return str(expression(query))
    except (ValueError, SyntaxError, TypeError, ArithmeticError, sp.PolynomialError):
        return None
