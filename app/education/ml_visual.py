"""Local, calculated plot. The five observations never include the prediction."""

import base64
from html import escape

from app.education.ml_course import CODE, DATA, TERMS, predict


def table(rows):
    return (
        '<table width="100%" cellspacing="2" cellpadding="6">'
        + "".join(
            "<tr>"
            + "".join(
                f'<td bgcolor="{("#fbe3ee" if i == 0 else "#fdf6fa")}">{escape(str(cell))}</td>'
                for cell in row
            )
            + "</tr>"
            for i, row in enumerate(rows)
        )
        + "</table>"
    )


def plot(hours):
    y = predict(hours)
    assert all(predict(x) == target for x, target in DATA)
    px = lambda x: 44 + x * 47
    py = lambda mark: 176 - 1.5 * mark
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="450" height="222"><g font-size="12" font-family="Segoe UI" fill="#452b41">'
    ]
    for mark in range(0, 101, 20):
        svg.append(
            f'<path d="M44 {py(mark)}H420" stroke="#eadbe7"/><text x="9" y="{py(mark) + 4}">{mark}</text>'
        )
    for x in range(9):
        svg.append(f'<text x="{px(x) - 3}" y="194">{x}</text>')
    svg.append('<text x="44" y="15">Marks</text><text x="195" y="214">Study hours</text>')
    svg.append(f'<path d="M44 {py(predict(0))} L420 {py(predict(8))}" stroke="#883059" stroke-width="2"/>')
    for x, m in DATA:
        svg.append(f'<circle cx="{px(x)}" cy="{py(m)}" r="5" fill="#14775e"/>')
    svg.append(
        f'<path d="M{px(hours)} 176V{py(y)}H44" stroke="#c14443" stroke-dasharray="4 4" fill="none"/><circle cx="{px(hours)}" cy="{py(y)}" r="9" fill="none" stroke="#c14443" stroke-width="3"/></g></svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode("".join(svg).encode()).decode()


def material(unit, focus, slide):
    if unit == 2:
        return table(
            [
                ("Explicit programming", "Supervised ML"),
                ("Write rules", "Fit a model to labelled examples"),
                ("Apply fixed instructions", "Predict from learned patterns"),
                ("Calculator", "Spam classifier"),
            ]
        )
    if unit == 3:
        return table([("Term", "Meaning"), *TERMS])
    if unit == 4:
        h = 6 if not focus else focus - 1
        value = predict(h)
        return (
            f'<img src="{plot(h)}" width="410" height="202"/><p>Dots · training data &nbsp; Ring · model output</p>'
            f'<p style="color:#943649"><b>10 × {h} + 20 = {value} / 100</b></p>'
            + (
                "<p>Illustrative data only. This does not forecast real grades.</p>"
                if slide
                else table([("Study hours", "Marks"), *DATA])
            )
        )
    if unit == 5:
        return (
            '<table width="100%" cellpadding="4">'
            + "".join(
                f'<tr><td bgcolor="{("#ffd5e4" if i == focus else "#f9f2f6")}">{i}</td><td bgcolor="{("#ffd5e4" if i == focus else "#f9f2f6")}"><code>{escape(line)}</code></td></tr>'
                for i, line in enumerate(CODE, 1)
            )
            + "</table><p>Output &nbsp; <code>[80.]</code></p>"
        )
    return ""
