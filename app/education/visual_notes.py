"""Bounded, script-free diagrams and document fragments shared by Qt and export."""

import base64
import re
import textwrap
from dataclasses import dataclass
from functools import lru_cache
from html import escape
from typing import Literal


@dataclass(frozen=True)
class Visual:
    kind: Literal["process", "map", "compare", "timeline", "motion"]
    caption: str
    labels: tuple[str, ...]

    def __post_init__(self):
        if (
            self.kind not in ("process", "map", "compare", "timeline", "motion")
            or not 2 <= len(self.labels) <= 6
        ):
            raise ValueError("Invalid visual")
        if len(set(self.labels)) != len(self.labels) or any(
            not s.strip() or len(s) > 90 for s in self.labels
        ):
            raise ValueError("Unclear visual labels")


def choose(p):
    topic = p.title.split(" · ")[0].casefold()
    if getattr(p,"narrated",False):
        term=p.title.rsplit(" · ",1)[-1].casefold()
        if topic in ("water cycle","the water cycle","hydrological cycle"):
            paths={
                "evaporation":("Liquid at the surface","Molecules escape","Water vapour"),
                "condensation":("Moist air","Cooling to the dew point","Liquid droplets"),
                "precipitation":("Cloud particles","Growth of drops or ice","Rain or snow reaches land"),
                "infiltration":("Surface water","Spaces between soil particles","Water in soil"),
                "runoff":("Rain on a paved slope","Downhill surface flow","Drain or stream"),
                "transpiration":("Water in soil","Roots and stem","Leaves","Vapour in air"),
                "sublimation":("Solid ice","Direct change of state","Water vapour"),
                "ice melt":("Snow or ice","Energy absorbed","Liquid water"),
            }
            if term in paths:return Visual("process", "One possible water pathway",paths[term])
        if topic=="plate tectonics" and term=="plate boundaries":
            return Visual("compare","Relative plate motion",("Divergent | Move apart","Convergent | Move together","Transform | Slide past"))
        if topic=="plate tectonics" and term=="seafloor spreading":
            return Visual("process","At a spreading ridge",("Plates separate","Magma rises","Rock solidifies","New oceanic crust"))
    if p.graph or not p.section_start:
        return None
    if topic == "uniform motion":
        return Visual("motion", "Illustration · constant speed of 2 m/s", ("Time (s)", "Distance (m)"))
    if "cia triad" in topic:
        return Visual(
            "map",
            "CIA triad",
            (
                "Confidentiality · who can read?",
                "Integrity · did it change?",
                "Availability · can we access it?",
            ),
        )
    if re.search(r"\bnetizens?\b", topic):
        return Visual(
            "process",
            "Before posting a class photo",
            (
                "Check who appears in the photo",
                "Did everyone agree?",
                "Keep it private",
                "Use only the agreed audience",
            ),
        )
    if "security patch" in topic:
        return Visual(
            "compare",
            "What changes after a patch?",
            (
                "Before | A known defect may expose data",
                "After | The update fixes the specified defect",
                "Still needed | Check for future updates",
            ),
        )
    if "artificial intelligence" in topic:
        return Visual(
            "process",
            "From broad field to specialist area",
            ("Artificial intelligence", "Machine learning", "Deep learning"),
        )
    if "neural network" in topic:
        return Visual(
            "process",
            "One forward pass",
            ("Input features", "Weighted sum plus bias", "Activation", "Output to the next layer"),
        )
    if "packet switching" in topic or "computer networking" in topic:
        return Visual(
            "process",
            "Example packet route between networks",
            ("Source device", "Local router", "Destination network", "Receiving device"),
        )
    if "chain rule" in topic:
        return Visual(
            "process",
            "Differentiate a composite function",
            (
                "Identify inner and outer functions",
                "Differentiate the outer at the inner value",
                "Multiply by the inner derivative",
            ),
        )
    if "product rule" in topic:
        return Visual("map", "Two contributions to (uv)′", ("Change in u · u′v", "Change in v · uv′"))
    steps = tuple(
        re.sub(r"^(?:step\s*)?\d+[.:)]\s*", "", s.strip(), flags=re.IGNORECASE)
        for s in re.split(r"\s*(?:→|->)\s*", p.flow)
        if s.strip()
    )
    if (
        2 <= len(steps) <= 6
        and all(s.strip() and len(s) <= 90 for s in steps)
        and len(set(steps)) == len(steps)
    ):
        if all(re.match(r"^\d{4}\b", s) for s in steps) and list(steps) == sorted(steps):
            return Visual("timeline", "Sequence of events", steps)
        if any(
            re.match(
                r"(define|identify|understand|explain|teach|discuss|describe|introduce)\b", s, re.IGNORECASE
            )
            for s in steps
        ):
            return Visual("map", "Learning goals", steps)
        return Visual("process", "Follow the steps", steps)
    labels = tuple(s.lstrip("- ") for s in p.roadmap.splitlines())
    if (
        2 <= len(labels) <= 6
        and len(set(labels)) == len(labels)
        and all(s.strip() and len(s) <= 65 for s in labels)
    ):
        return Visual("map", "Topics in this unit", labels)
    return None


@lru_cache(maxsize=64)
def diagram(v, focus=0):
    if v.kind == "motion":
        points = [(t, 2 * t) for t in range(6)]
        line = " ".join(f"{60 + 72 * t},{193 - 16 * d}" for t, d in points)
        labels = "".join(
            f'<circle cx="{60 + 72 * t}" cy="{193 - 16 * d}" r="4" fill="#15745e"/><text x="{60 + 72 * t}" y="211">{t}</text><text x="31" y="{198 - 16 * d}">{d}</text>'
            for t, d in points
        )
        if 1 <= focus <= len(points):
            t, d = points[focus - 1]
            labels += f'<circle cx="{60 + 72 * t}" cy="{193 - 16 * d}" r="9" fill="none" stroke="#ffc664" stroke-width="3"/>'
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="466" height="241" viewBox="0 0 466 241">
        <g fill="#452b41" font-size="13" text-anchor="middle">
        <path d="M60 23V193H444" fill="none" stroke="#893a62"/>
        <polyline points="{line}" fill="none" stroke="#15745e" stroke-width="3"/>
        {labels}<text x="69" y="15">Distance (m)</text><text x="244" y="233">Time (s)</text>
        <text x="169" y="60">d = 2t</text></g></svg>"""
        return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    if v.caption == "Before posting a class photo" and len(v.labels) == 4:
        a, b, c, d = map(escape, v.labels)
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="466" height="203" viewBox="0 0 466 203">
        <g stroke="#167660" fill="#e6f7f1" stroke-width="1.5">
        <rect x="93" y="3" width="280" height="32" rx="15"/>
        <path d="M233 35v16m-5 -6l5 6 5 -6 M233 52L354 89 233 126 112 89Z"/>
        <path d="M112 89H92V157m-5 -6l5 6 5 -6 M354 89H363V157m-5 -6l5 6 5 -6" fill="none"/>
        <rect x="10" y="160" width="164" height="36" rx="8"/>
        <rect x="249" y="160" width="215" height="36" rx="8"/></g>
        <g fill="#263e34" font-family="Segoe UI" font-size="13" text-anchor="middle">
        <text x="233" y="24">{a}</text><text x="233" y="94">{b}</text>
        <text x="57" y="125">No</text><text x="397" y="125">Yes</text>
        <text x="92" y="182">{c}</text><text x="356" y="182">{d}</text></g></svg>"""
        if 1 <= focus <= 4:
            tag = ['<rect x="93"', '<path d="M233', '<rect x="10"', '<rect x="249"'][focus - 1]
            svg = svg.replace(
                tag, tag.split(" ")[0] + ' stroke="#ffc664" stroke-width="3" ' + tag.split(" ", 1)[1]
            )
        return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    rows = []
    y = 6
    prev = 0
    for i, label in enumerate(v.labels):
        lines = textwrap.wrap(label, 38)
        h = 18 + len(lines) * 20
        if v.kind == "map":
            start = prev if i else y + h // 2
            rows.append(
                f'<path d="M13 {start} V{y + h // 2} H34" stroke="#15745e" fill="none" stroke-width="2"/>'
            )
        elif i:
            rows.append(
                f'<path d="M245 {y - 21} v15 m-5 -5 l5 5 5 -5" stroke="#15745e" fill="none" stroke-width="2"/>'
            )
        prev = y + h // 2
        border = "#ffc664" if i + 1 == focus else "#5f9887"
        radius = 18 if i in (0, len(v.labels) - 1) and v.kind == "process" else 6
        rows.append(
            f'<rect x="34" y="{y}" rx="{radius}" width="422" height="{h}" fill="#e6f7f1" stroke="{border}" stroke-width="2"/>'
        )
        rows.append(f'<text x="50" y="{y + 24}" fill="#15634d" font-weight="600">{i + 1:02}</text>')
        for j, line in enumerate(lines):
            rows.append(f'<text x="83" y="{y + 24 + 20 * j}" fill="#402b42" font-weight="500">{escape(line)}</text>')
        y += h + 22
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="932" height="{(y - 16) * 2}" viewBox="0 0 466 {y - 16}"><g font-family="Segoe UI, Arial, sans-serif" font-size="13">{"".join(rows)}</g></svg>'
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def clean(text):
    # A JSON decoder may already have interpreted the f in a TeX fraction.
    text = text.replace("\frac{", r"\frac{")
    text = re.sub(r"\$\s*([A-Za-z])\s*\$",r"\1",text)
    text = re.sub(r"\$\s*([^$\n]*[=^\\][^$\n]*)\s*\$", r"\1", text)
    text = text.replace("\\times", "×").replace("\times", "×").replace("\\cdot", "·")
    text = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\^(\d+)", lambda m: m[1].translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")), text)
    lines_out = []
    in_table = False
    for raw_ln in re.sub(r"(?m)^#{1,6}\s+|\x60{1,3}", "", text).splitlines():
        s = raw_ln.strip()
        if s.startswith("|") and s.endswith("|") and s.count("|") >= 2:
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r"[-:\s]+", c) for c in cells):
                continue
            if not in_table:
                lines_out.append('<table width="100%" cellpadding="6" cellspacing="1" bgcolor="#ecdce5">')
                in_table = True
                tag = "th"
                bg = "#fae6ee"
            else:
                tag = "td"
                bg = "#fffafa"
            row_html = "".join(f'<{tag} bgcolor="{bg}" align="left">{escape(c)}</{tag}>' for c in cells)
            lines_out.append(f"<tr>{row_html}</tr>")
            continue
        if in_table:
            lines_out.append("</table>")
            in_table = False
        if s.startswith("> "):
            lines_out.append(f'<div style="background:#fae6ee;border-left:3px solid #9e2452;padding:6px 10px;margin:4px 0">{escape(s[2:])}</div>')
        else:
            lines_out.append(escape(s))
    if in_table:
        lines_out.append("</table>")
    safe = "<br>".join(lines_out)
    safe = re.sub(r"\*\*([^*\n]{1,120})\*\*", r"<b>\1</b>", safe)
    return re.sub(r"==([^=\n<>]{1,100})==",r'<b style="background-color:#d4f4e5;color:#115d4b">\1</b>',safe)

def revision_index(pages):
    return '<h2>Quick revision</h2><ol>'+''.join(
        f'<li><a style="color:#16644f" href="#concept-{i}">{clean(p.title)}</a><br>{clean(p.definition)}</li>'
        for i,p in enumerate(pages,1))+'</ol>'


def panel(name, body, color="#982552", bg="#fbe9f0"):
    return f'<table width="100%" cellpadding="10" cellspacing="0"><tr><td bgcolor="{bg}"><b style="color:{color}">{escape(name)}</b><br>{body}</td></tr></table><br>'


def picture(v, focus=0, compact=False):
    if not v:
        return ""
    label = f'<p style="color:#186752"><b>{escape(v.caption)}</b></p>'
    if v.kind == "compare":
        return (
            label
            + '<table width="100%" cellpadding="8">'
            + "".join(
                "<tr>"
                + "".join('<td bgcolor="#e4f2ed">' + clean(cell) + "</td>" for cell in row.split(" | "))
                + "</tr>"
                for row in v.labels
            )
            + "</table>"
        )
    alt = escape(" → ".join(v.labels))
    size = ' width="400"' if compact else ' width="520"'
    return label + f'<p><img{size} src="{diagram(v, focus)}" alt="{alt}"/></p>'


def document(p, mode, slide=False, focus=0):
    from app.education.ml_visual import material
    extra=material(getattr(p,"ml_unit",0),focus,slide)
    visual = choose(p)
    html = f"<h2>{clean(p.title)}</h2>" + panel("Key idea", clean(p.definition)) + picture(visual, focus)
    if slide:
        if extra:
            return f"<h2>{clean(p.title)}</h2>"+extra+"<p>"+clean(p.definition)+"</p>"
        if visual:
            return (
                '<table width="100%" cellpadding="5"><tr><td valign="top">'
                + f"<h2>{clean(p.title)}</h2><p><b>Key idea:</b> {clean(p.definition)}</p>"
                + "<p>"
                + clean(p.explanation)
                + "</p>"
                + (f"<p><b>Example:</b> {clean(p.example)}</p>" if p.example else "")
                + '</td><td width="480" valign="top">'
                + picture(visual, focus, compact=True)
                + "</td></tr></table>"
            )
        return (
            html
            + "<p>"
            + clean(p.explanation)
            + "</p><p>"
            + clean(p.example if p.example else p.question)
            + "</p>"
        )
    html += extra
    gallery = getattr(p, "images", None) or ([{"url": p.image_url, "title": p.title, "credit": getattr(p, "image_credit", "")}] if getattr(p, "image_url", "") else [])
    if gallery:
        cells = []
        for img in gallery[:3]:
            u = escape(img.get("url", ""), quote=True)
            cap = escape((img.get("credit") or img.get("title") or "")[:45])
            cells.append(
                f'<td align="center" valign="top" bgcolor="#fffafa" style="padding:8px">'
                f'<img src="{u}" width="210" alt="{cap}"/><br>'
                f'<span style="color:#765d6b;font-size:11px">{cap}</span></td>'
            )
        html += panel("Visual Reference", f'<table width="100%" cellpadding="6" cellspacing="6"><tr>{"".join(cells)}</tr></table>', "#186752", "#f8eff3")
    if getattr(p,"narrated",False):
        term=p.title.rsplit(" · ",1)[-1]
        if len(term)>2 and re.search(re.escape(term),p.definition,re.I):
            html=html.replace(clean(p.definition),clean(re.sub(re.escape(term),lambda m:"=="+m[0]+"==",p.definition,count=1,flags=re.I)),1)
    if p.flow and (not visual or visual.caption not in ("Follow the steps", "Sequence of events")):
        html += "<p>" + clean(p.flow) + "</p>"
    html += (
        "<h3>Clear Explanation</h3><p>"
        + clean(p.explanation if mode != "Overview" else p.explanation.splitlines()[-1])
        + "</p>"
    )
    if p.example and getattr(p,"ml_unit",0)!=5:
        body = clean(p.example)
        if "print(" in p.example or "def " in p.example:
            body = "<pre>" + escape(p.example) + "</pre>"
        html += panel("Worked example", body, "#16644f", "#e5f6ee")
    if p.mistake:
        html += panel("Watch for", clean(p.mistake), "#963e2d", "#fff0e7")
    if mode != "Overview":
        for name, value in (
            ("Goal", p.objective),
            ("Before you start", p.prerequisite),
            ("Learning roadmap", p.roadmap),
        ):
            if value:
                html += f"<p style='color:#765d6b'><b>{name}:</b> &nbsp; {clean(value)}</p>"
    return (
        html
        + "<h3>Recall without looking</h3><p>"
        + clean(p.question)
        + "</p><p style='color:#705568'>"
        + clean(p.status)
        + "</p>"
    )
