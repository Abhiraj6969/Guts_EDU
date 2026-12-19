"""Reject recognizable unsupported reasoning, without asserting general proof validity."""

import re


def unnumber(text):
    return re.sub(r"^(?:(?:\d+[.)]|\(\d+\))\s+)+", "", text.strip())


def check_reasoning(text):
    # Explicit SI volume equalities, including scientific notation in worked solutions.
    from decimal import Decimal

    number = r"([+−-]?\d[\d,]*(?:\.\d+)?)"
    for match in re.finditer(
        number + r"(?:\s*[×x*]\s*10\^([+-]?\d{1,3}))?\s*m(?:³|\^3)\s*=\s*" + number + r"\s*km(?:³|\^3)", text
    ):
        value, power, result = match.groups()

        def decimal(s):
            return Decimal(s.replace(",", "").replace("−", "-"))

        if decimal(value).scaleb(int(power or 0) - 9) != decimal(result):
            raise ValueError(
                "Volume conversion failed. Divide cubic metres by one billion to obtain cubic kilometres."
            )
    clean = re.sub(r"['*~\x60]", "", text.casefold())
    if re.search(
        r"\b(?:ethernet )?hubs?\s+(?:uses?|learns?|maintains?|consults?|looks? up|checks?|reads?)\b[^.\n]{0,50}\bmac\b",
        clean,
    ):
        raise ValueError("An Ethernet hub repeats signals. A switch can learn MAC addresses.")
    if re.search(r"\b(?:prove|proof of|show)\b.{0,45}\bpythagor", clean, re.DOTALL) and re.search(
        r"\b(?:using|use|assume|apply|by|according to)\s+(?:the )?pythagor", clean
    ):
        raise ValueError("The proof invokes its own theorem.")
    for sentence in re.split(r"[.!?\n]", clean):
        for op, name in (("∨", "disjunction"), ("∧", "conjunction")):
            if name + " elimination" in sentence and re.search(
                r"(?:derive|infer|conclude|obtain|yield\w*)\s+\w+\s*(?:"
                + op
                + r"|\b"
                + ("or" if op == "∨" else "and")
                + r"\b)\s*\w+",
                sentence,
            ):
                raise ValueError(
                    "Check the inference rule. Introducing a connective differs from eliminating it."
                )
    goal = re.search(r"\b(?:prove|show|establish)\s+(?:that\s+)?([^\n.,;]+)", clean)
    if goal:
        norm = lambda s: re.sub(r"[\s()^]", "", s.replace("²", "2").replace("the ", ""))
        target = norm(goal[1])
        if len(target) > 3 and any(
            target in norm(p)
            for p in re.findall(r"(?:assume|using|by|given|apply)\s+(?:that\s+)?([^\n.,;]+)", clean)
        ):
            raise ValueError("Possible circular proof. Establish the conclusion independently.")
