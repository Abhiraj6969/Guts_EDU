"""Lesson hierarchy and a separate prerequisite DAG for the built-in exercises."""

import networkx as nx

from app.education.skills import GRAPH, ORDER

CURRICULUM = nx.DiGraph()
CURRICULUM.add_edges_from(
    [
        ("Mathematics", "Arithmetic"),
        ("Arithmetic", "addition"),
        ("Arithmetic", "multiplication"),
        ("Mathematics", "Algebra"),
        ("Algebra", "linear equations"),
    ]
)
OBJECTIVES = {
    "addition": ("Apply", "Combine two quantities."),
    "multiplication": ("Apply", "Find the total in equal groups."),
    "linear equations": ("Analyze", "Use inverse operations to isolate an unknown."),
}


def lesson_plan(skill, estimates):
    dependencies = nx.ancestors(GRAPH, skill)
    chapter = next(CURRICULUM.predecessors(skill))
    return {
        "subject": next(CURRICULUM.predecessors(chapter)),
        "chapter": chapter,
        "objective": OBJECTIVES[skill][1],
        "bloom": OBJECTIVES[skill][0],
        "sequence": [
            node
            for node in ORDER
            if node == skill or (node in dependencies and estimates.get(node, 0.2) < 0.7)
        ],
    }
