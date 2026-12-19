"""Small, bounded symbolic operations for classroom exercises."""

import json
import re

import sympy as sp


def operation(query, parse, x):
    for prefix, fn in (
        ("differentiate ", sp.diff),
        ("derivative of ", sp.diff),
        ("integrate ", sp.integrate),
    ):
        if query.startswith(prefix):
            value = fn(parse(query[len(prefix) :]), x)
            return f"{value} + C" if fn == sp.integrate else str(value)
    match = re.fullmatch(r"limit (.+) as x (?:->|approaches) (-?\d{1,4})", query)
    if match:
        return str(sp.limit(parse(match[1]), x, int(match[2])))
    if len(query) > 250:
        return None
    for prefix in ("determinant ", "transpose ", "dot ", "cross ", "probability "):
        if not query.startswith(prefix):
            continue
        data = json.loads(query[len(prefix) :])
        if prefix == "probability ":
            if (
                len(data) == 2
                and all(type(i) is int for i in data)
                and 0 <= data[0] <= data[1]
                and data[1] > 0
            ):
                return str(sp.Rational(*data))
            raise ValueError
        if (
            not isinstance(data, list)
            or not 1 <= len(data) <= 4
            or not all(
                isinstance(row, list)
                and 1 <= len(row) <= 4
                and all(type(i) is int and abs(i) <= 10000 for i in row)
                for row in data
            )
        ):
            raise ValueError
        matrix = sp.Matrix(data)
        if prefix == "determinant " and matrix.is_square:
            return str(matrix.det())
        if prefix == "transpose ":
            return str(matrix.T.tolist())
        if matrix.rows == 2:
            a, b = matrix.row(0), matrix.row(1)
            if prefix == "dot ":
                return str(a.dot(b))
            if prefix == "cross " and matrix.cols == 3:
                return str(list(a.cross(b)))
        raise ValueError
    return None
