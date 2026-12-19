"""Bounded tool orchestration for multi-part local tutoring questions."""

import asyncio
import re
from dataclasses import dataclass

from app.retrieval.documents import retrieve
from app.verification.math import calculate
from app.cognition.supervisor import Supervisor, Task, Worker


@dataclass
class Evidence:
    passages: list
    calculations: dict
    actions: list


def _search(rows, question):
    queries = [question]
    compare = re.fullmatch(r"compare (.{2,80}?) (?:and|with) (.{2,80}?)[?.]?", question.strip(), re.I)
    if compare:
        queries = list(compare.groups())
    passages = []
    seen = set()
    for query in queries:
        for source in retrieve(rows, query):
            key = (source["title"], source["page"], source["body"])
            if key not in seen:
                passages.append(source)
                seen.add(key)
    action = "Retrieved local passages for each comparison topic." if compare else "Searched local passages."
    return passages[:4], action


def _calculate(question):
    calculations = {}
    for expression in re.findall(r"`([^`]{1,120})`", question)[:3]:
        value = calculate(expression)
        if value is not None:
            calculations[expression] = value
    return calculations


def _join(search, calculations):
    passages, action = search
    actions = [action] if action else []
    if calculations:
        actions.append("Checked the supplied expressions with SymPy.")
    return Evidence(passages, calculations, actions)


def collect(rows, question):
    return _join(_search(rows, question) if rows else ([], None), _calculate(question))


async def _retrieve_worker(argument, inputs):
    return await asyncio.to_thread(_search, *argument)


async def _math_worker(question, inputs):
    return await asyncio.to_thread(_calculate, question)


async def _verify_worker(argument, inputs):
    return _join(inputs.get("sources", ([], None)), inputs.get("math", {}))


supervisor = Supervisor({
    "retrieval": Worker(_retrieve_worker, lambda x: isinstance(x, tuple) and len(x) == 2,
                        lambda x: all(r["body"].strip() for r in x[0]), 65, "ollama"),
    "math": Worker(_math_worker, lambda x: isinstance(x, str),
                   lambda x: isinstance(x, dict) and all(isinstance(v, str) for v in x.values()), 10),
    "verification": Worker(_verify_worker, lambda x: x is None, lambda x: isinstance(x, Evidence), 2),
})


async def supervised_collect(rows, question):
    plan = {}
    if rows:
        plan["sources"] = Task("retrieval", (rows, question))
    if "`" in question:
        plan["math"] = Task("math", question)
    plan["evidence"] = Task("verification", needs=tuple(plan))
    board = await supervisor.execute(plan)
    if not board.complete:
        raise RuntimeError("A required evidence check did not complete.")
    return board.results["evidence"]


async def desktop_evidence(build_context, question):
    """Run scoped desktop retrieval and explicit expression checks before generation."""
    async def context_worker(_, inputs):
        return await asyncio.to_thread(build_context)

    async def merge(_, inputs):
        passages, prompt, context = inputs["context"]
        if "math" in inputs:
            context = {"checked_calculations": inputs["math"], **context}
        return passages, prompt, context

    def valid(value):
        return (isinstance(value, tuple) and len(value) == 3 and
                isinstance(value[0], str) and isinstance(value[1], str) and isinstance(value[2], dict))

    local = Supervisor({
        "context": Worker(context_worker, lambda x: x is None, valid, 65, "ollama"),
        "math": supervisor.registry["math"],
        "join": Worker(merge, lambda x: x is None, valid, 2),
    })
    plan = {"context": Task("context")}
    if "`" in question:
        plan["math"] = Task("math", question)
    plan["ready"] = Task("join", needs=tuple(plan))
    board = await local.execute(plan)
    if not board.complete:
        raise RuntimeError("Required desktop context unavailable")
    return board.results["ready"]
