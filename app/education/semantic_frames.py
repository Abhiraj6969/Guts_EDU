"""Whole-assertion patterns for common introductory concepts.

These patterns bind a relation and its arguments. Unconsumed qualifications and
negations must go to clarification rather than a mastery update.
"""

import re

FEATURE = r"(?:input|feature)(?: value)?"
PARAM = r"(?:weights?|parameters?)"
NO_UPDATE = r"(?:updates?|changes?)"
EQUIVALENT = {
    "inputs": (
        r"(?:the )?(?:measured )?(?:height|temperature|mass|length) of (?:a|the) (?:room|plant|tree|person|sample)(?: in (?:degrees|meters|centimeters|grams))?",
    ),
    "weights": (
        rf"(?:it|a weight) (?:multiplies|scales) (?:the|a|each) {FEATURE}",
        rf"multiply (?:a|the|each) {FEATURE} by its weight(?: to get its contribution)?",
    ),
    "bias": (r"(?:a|an) (?:fixed |constant )?additive (?:term|offset)(?: before activation)?",),
    "training": (r"(?:the )?labels (?:of|from) (?:the )?(?:examples|data) used to (?:train|fit) the model",),
    "testing": (
        rf"(?:the )?{PARAM} (?:stay|remain) (?:frozen|fixed|unchanged)",
        rf"(?:there are )?no {NO_UPDATE} to (?:the )?{PARAM} during (?:final evaluation|testing)",
    ),
    "generalization": (
        r"(?:it|the model) can (?:predict|perform) (?:well|accurately) (?:for|on) (?:examples|data) it has never seen",
    ),
    "denominator": (
        r"(?:the )?(?:total )?(?:number|count) of equal (?:shares|parts) (?:making up|in) (?:one|a) (?:whole|unit)",
    ),
    "dns": (r"(?:the |an? )?ipv4 or ipv6 address (?:for|of) (?:the|a) (?:host|hostname)",),
    "loop": (
        r"(?:it )?(?:executes|repeats) (?:its body|the loop body) for each (?:item|element)(?: in (?:a|the) (?:sequence|list))?",
    ),
    "density": (
        r"divide (?:the sample's|its|the) mass by (?:its|the sample's|the) volume",
        r"(?:take (?:its|the) mass and divide it|divide (?:its|the) mass) by the space (?:it|the sample) occupies",
    ),
}
MISCONCEPTIONS = {
    "inputs": (r"(?:the )?(?:final )?predicted (?:class|output) (?:of|from) (?:this|the) same forward pass",),
    "generalization": (r"(?:reproducing|memorizing) (?:a lookup table of )?the training labels only",),
    "denominator": (r"(?:only )?the (?:shaded|selected) (?:parts|pieces)",),
    "training": (r"(?:the )?labels (?:of|from) (?:the )?(?:test|held.out) (?:set|examples|data)",),
    "dns": (r"(?:the )?contents of (?:the|a) (?:homepage|web page)",),
    "loop": (r"(?:it )?guarantees (?:that )?the body executes exactly (?:twice|once)",),
    "density": (r"multiply (?:the )?mass by (?:the )?volume(?: of the (?:sample|liquid))?",),
    "bias": (r"(?:a|the) constant that multiplies the (?:whole |weighted )?sum",),
}


def relation(skill, text):
    if skill == "weighted-sum":
        match = re.fullmatch(r"\(?\s*(3\s*[×*]\s*2|2\s*[×*]\s*3)\s*\)?\s*\+\s*1\s*=\s*([+-]?\d{1,10})", text)
        if match and text.count("(") == text.count(")"):
            return int(match[2]) == 7
    for verdict, patterns in ((True, EQUIVALENT), (False, MISCONCEPTIONS)):
        if any(re.fullmatch(pattern, text) for pattern in patterns.get(skill, ())):
            return verdict
    return None
