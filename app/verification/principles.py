"""Small, local subject constraints for generation. Never execute student programs."""
import re
from app.verification.examples import ILLUSTRATIONS, repair_output


PRINCIPLES = (
    (r"\bpython\b", r"\b(?:functions?|returns?|arguments?|parameters?)\b",
     "An ordinary Python function runs its body until control returns or an exception escapes. "
     "Falling off the end returns None. Printing is a side effect, separate from returning. "
     "Generators and async functions have different call semantics."),
    (r"\bjava\b", r"\b(?:objects?|references?|methods?|arguments?|parameters?|pass\w*)\b",
     "Java uses pass-by-value. For an object the copied value is a reference. "
     "Mutating the shared object can be visible to the caller. Rebinding the parameter cannot rebind the caller's variable."),
    (r"\b(?:tables?|database\w*|sql|schema)\b", r"\b(?:keys?|unique|duplicates?)\b",
     "A primary key constrains the complete key tuple within its own table. Different tables have separate uniqueness domains. "
     "A foreign key can refer to a key in another table. Distinguish a column name, a value and a constraint."),
    (r"\b(?:networks?|networking|ip|ipv4|ipv6)\b",r"\b(?:addresses|address|unique)\b",
     "IP addresses belong to interfaces. Distinguish uniqueness within a subnet from reuse across isolated networks and changes over time."),
    (r"\b(?:demand|supply|economics)\b",r"\b(?:price|equilibrium|market)\b",
     "State which curve shifts and what stays fixed. The direction of a price change depends on supply elasticity and simultaneous shifts."),
    (r"\b(?:speed|velocity|motion|acceleration)\b",r"\b(?:constant|direction|accelerat\w*)\b",
     "Velocity is a vector. Speed is its magnitude. A change in direction can change velocity at constant speed."),
    (r"\b(?:neural|weights?|neurons?)\b",r"\b(?:weights?|importance|contribution)\b",
     "One input contributes its value times its signed weight. The weight alone is not feature importance. Input scale matters."),
)


def guidance(topic, question):
    content = topic + " " + question
    selected = [fact for scope,focus,fact in PRINCIPLES
                if re.search(scope,content,re.I) and re.search(focus,content,re.I)]
    if not selected:
        return ""
    return "\nRelevant constraints. Use them only when applicable and construct your own example. " + " ".join(selected[:2])


# Narrow checks on affirmative claims. Do not turn a quoted misconception into a fact.
CONFLICTS = (
    r"\b(?:exit|return|stop)\w* (?:immediately )?after (?:executing )?(?:the )?first statement\b|"
    r"\b(?:returns?|returning) (?:nothing|void) (?:by default|implicitly)\b",
    r"\bjava (?:passes|pass) (?:its )?objects? by reference\b|\bobjects? (?:are|is) passed by reference\b",
    r"\b(?:different|two|separate) tables (?:cannot|can not|can't|must not) (?:have|share|use) (?:a |the same )?primary key",
)


def needs_review(hints):
    return any(fact in hints for _, _, fact in PRINCIPLES[:len(CONFLICTS)])


def next_illustration(hints, previous):
    """Keep a reviewed correction grounded when the student wants another example."""
    for (_, _, fact), pair in zip(PRINCIPLES, ILLUSTRATIONS):
        if fact in hints and previous == fact + " " + pair[0]:
            return pair[1] + " " + fact


def review_answer(hints, answer, previous=""):
    if "[Incomplete response:" in answer:
        return answer
    if PRINCIPLES[0][2] in hints:
        answer = repair_output(answer)
    for (_, _, fact), conflict, examples in zip(PRINCIPLES, CONFLICTS, ILLUSTRATIONS):
        if fact in hints and re.search(conflict, answer.replace("*",""), re.I):
            return fact + " " + examples[int(examples[0] in previous)]
    return answer
