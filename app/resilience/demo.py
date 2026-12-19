from typing import Literal

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.cognition.facts import definition
from app.providers.mock import MockProvider
from app.resilience.remote import Gate, Limits
from app.resilience.session_route import Route, SessionRoute

router = APIRouter()


@router.get("/demo/resilience", response_class=HTMLResponse)
def demo():
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>GUTS recovery simulator</title><style>
    body{max-width:42rem;margin:8vh auto;padding:1rem;background:#132c29;color:#f5f3e7;font:1.1rem/1.6 system-ui}
    h1{line-height:1.15}select,button{font:inherit;padding:.45rem;border-radius:.4rem}
    article{padding:1rem;margin:1rem 0;background:#20443e;border:1px solid #638477}
    </style><main><h1>GUTS recovery simulator</h1><p>Ask “What is density?” while a simulated provider changes availability.</p>
    <label>Provider condition <select id="condition"><option value="normal">Available</option>
    <option value="429">Daily quota exhausted</option><option value="503">Server overloaded</option>
    <option value="offline">Internet disconnected</option></select></label> <button id="run">Run</button>
    <article aria-live="polite" id="answer">Choose a condition to test.</article></main>
    <script>run.onclick=async()=>{run.disabled=true;try{const res=await fetch('/demo/resilience/'+condition.value);
    const item=await res.json();answer.textContent=item.route+' · '+item.answer+' ('+item.calls+' simulated calls)'}
    catch{answer.textContent='The local server is unavailable.'}finally{run.disabled=false}}</script></html>"""


@router.get("/demo/resilience/{scenario}")
async def simulate(scenario: Literal["normal", "429", "503", "offline"]):
    mock = MockProvider(scenario)
    gate = Gate(Limits(10, 1000, 50, 1), day=lambda: 1, threshold=2)
    async def simulated(messages):
        return await gate.run(lambda: mock.answer(messages), tokens=12)

    async def local(messages):
        return definition(messages[-1]["content"])

    session = SessionRoute(Route("Simulated provider", simulated), Route("Local definition", local))
    route, answer = await session.answer([{"role":"user","content":"What is density?"}])
    return {"route": route, "calls": mock.calls, "answer": answer, "circuit": gate.state}
