"""Local generation workload. Outputs need external subject review."""
import asyncio
import json
from pathlib import Path
import sys
import time

from app.cognition.lesson_plan import prepare_lesson
from app.cognition.study_intent import learning_goal
from app.core.trace import notebook_progress, trace
from app.providers.desktop import LocalTeacher
from app.voice.synthesis import Synthesizer
from core.config import get_data_dir

TOPICS = [
    ("artificial intelligence", "Does a high accuracy on training photos guarantee good results on new photos?"),
    ("Python functions and parameters", "What happens if a function has no explicit return?"),
    ("Java", "Does Java pass objects by reference?"),
    ("computer networking", "Does every device always have one unique IP address?"),
    ("databases", "Can two tables share a primary key value?"),
    ("calculus", "Does a zero derivative always imply a local maximum?"),
    ("linear algebra", "Can I multiply any two rectangular matrices?"),
    ("physics of motion", "Can a body accelerate at constant speed?"),
    ("economics", "If demand rises, must market price always increase?"),
    ("operating systems", "Is concurrency the same as parallel execution?")]


async def run(output):
    teacher=LocalTeacher("qwen3:1.7b")
    manager=teacher.provider.manager
    voice=Synthesizer(get_data_dir()/"voices")
    voice.manager=manager
    with output.open("x",encoding="utf8") as log:
        def emit(**kw):
            print(json.dumps(kw),file=log,flush=True)

        for topic,question in TOPICS:
            teacher.history.clear()
            goal=learning_goal("I am new to "+topic)
            marks={}
            start=time.perf_counter()
            token=trace.set((start,marks))
            progress=notebook_progress.set(lambda name, outline: None)
            try:
                chapter,text,diagram=await prepare_lesson(teacher, goal.subject, "", "English", depth="detailed")
                emit(topic=topic,kind="module",seconds=time.perf_counter()-start,marks=marks,
                     generated="token" in marks,chapter=chapter,length=len(text),diagram=bool(diagram))
            except Exception as exc:
                emit(topic=topic,kind="module",error=repr(exc),marks=marks,seconds=time.perf_counter()-start)
                continue
            finally:
                trace.reset(token)
                notebook_progress.reset(progress)
            for prompt in (question,"Why? Give one different example using the same concept."):
                before=await manager.snapshot()
                row=dict(topic=topic,kind="turn",question=prompt,before=before)
                start=time.perf_counter()
                audio=[]
                async def render(sentence):
                    clip=await asyncio.to_thread(voice.wav,sentence)
                    if clip:
                        row["prepared_s"]=time.perf_counter()-start
                def say(sentence):
                    if not audio and len(sentence.split())>=3:
                        audio.append(asyncio.create_task(render(sentence)))
                def show(value):
                    if len(value.split())>=5 and "partial_s" not in row:
                        row.update(partial_s=time.perf_counter()-start,partial=value)
                teacher.on_partial,teacher.on_sentence=show,say
                try:
                    reply=await teacher.ask_text("Teach "+topic+" in two short sentences. Use this module as context. "
                        "Check its claims before using them. "+text[:1500],prompt)
                    row.update(reply=reply,seconds=time.perf_counter()-start,metrics=teacher.provider.latency)
                except RuntimeError as exc:
                    row.update(error=str(exc),seconds=time.perf_counter()-start)
                if audio:
                    await asyncio.gather(*audio,return_exceptions=True)
                teacher.on_partial=teacher.on_sentence=None
                emit(**row)


if __name__=="__main__":
    asyncio.run(run(Path(sys.argv[1])))
