"""Curated facts use versioned aliases, so only reviewed equivalents share answers."""

from functools import lru_cache

VERSION = 1
FACTS = {
    "photosynthesis": "Photosynthesis uses light energy to make sugars from carbon dioxide and water. Plants release oxygen in the process.",
    "inertia": "Inertia is the tendency of an object to keep its velocity unless a net external force acts on it.",
    "density": "Density is mass per unit volume, commonly measured in kilograms per cubic metre.",
}


@lru_cache(maxsize=128)
def _verified(concept, version, curriculum):
    if version == VERSION and curriculum == "general":
        return FACTS[concept]
    return None


def definition(question, version=VERSION, curriculum="general"):
    normalized = " ".join(question.lower().strip(" .?!").split())
    for prefix in ("define ", "what is ", "give the definition of "):
        if normalized.startswith(prefix):
            concept = normalized.removeprefix(prefix)
            if concept in FACTS:
                return _verified(concept, version, curriculum)
    return None
