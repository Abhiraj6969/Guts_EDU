"""Local paired text/voice routing evaluation. Freeze manifest before decoding."""
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys
import time
from app.cognition.classroom_tools import parse_call
from app.cognition.study_intent import ConversationWindow, learning_goal
from app.voice.local import Recognizer, UncertainSpeech
from app.voice.synthesis import Synthesizer
from core.config import get_data_dir


# Separate wording and subjects reserved for the final group.
SUBJECTS = [
    ("Java","जावा"), ("physics","भौतिकी"), ("economics","अर्थशास्त्र"),
    ("computer networking","कंप्यूटर नेटवर्किंग"), ("chemistry","रसायन विज्ञान"),
    ("machine learning","मशीन लर्निंग"), ("Python","पाइथन"), ("mathematics","गणित"),
    ("artificial intelligence","कृत्रिम बुद्धिमत्ता"), ("databases","डेटाबेस"),
    ("geography","भूगोल"), ("botany","वनस्पति विज्ञान"), ("algebra","बीजगणित")]
ACTIONS = "learn notes define switch calculate pause resume example language correct".split()
TEMPLATES = {
    "English": [
        "I want to study {}.", "Prepare notes on {}.", "What is {}?", "Switch to {}.",
        "Calculate {}.", "Pause teaching.", "Resume teaching.", "Give me another example.",
        "Speak in Hindi.", "Please correct my explanation of {}."],
    "Hindi": [
        "मुझे {} सीखना है।", "{} के नोट्स बनाओ।", "{} क्या है?", "अब {} पर चलो।",
        "{} कितना है?", "अभी रुको।", "फिर से पढ़ाना शुरू करो।", "एक और उदाहरण दो।",
        "अंग्रेजी में बोलो।", "मेरी {} की व्याख्या सुधारो।"],
    "Hinglish": [
        "Mujhe {} padhna hai.", "{} ke notes bana do.", "{} kya hai?", "Ab {} pe chalo.",
        "{} kitna hai?", "Zara ruko.", "Ab wapas padhaana start karo.", "Ek aur example do.",
        "Hinglish mein samjhao.", "Meri {} ki explanation correct karo."],
    "Mixed2": [
        "Mujhe {} basic se seekhna hai.", "{} ke detailed notes chahiye.", "What is {} in Hindi?",
        "Ab {} par chalo.", "{} solve karo.", "Abhi pause karo.", "Wapas wahi se start karo.",
        "Please ek example dikhao.", "Hindi mein batao.", "{} mein meri galti correct karo."],
}
RESERVED = {
    "English":["I'm new to {}.", "Make detailed notes about {}.", "Explain {}.", "Move to {}.",
               "Compute {}.", "Hold on.", "Pick up where we left off.", "Show me one example.",
               "Switch to Hinglish.", "Correct my definition of {}."],
    "Hindi":["{} सिखाओ।", "{} पर नोट्स बना दो।", "{} समझाओ।", "{} पर चलते हैं।",
             "{} हल करो।", "पढ़ाना रोको।", "पढ़ाई जारी रखो।", "उदाहरण बताओ।",
             "हिंदी में बताओ।", "{} के बारे में मेरी गलती सुधारो।"],
    "Hinglish":["{} shuru se sikhao.", "{} ki notes banao.", "{} samjhao.", "{} par chalo.",
                "{} kya hai?", "Ruk jao.", "Ab phir shuru karo.", "Ek example do.",
                "English mein bolo.", "{} ka definition correct karo."],
}


def dataset():
    for split,templates in (("development",TEMPLATES),("reserved",RESERVED)):
        for code,patterns in templates.items():
            lang = "Hinglish" if code=="Mixed2" else code
            for j in range(3 if split=="development" else 1):
                for i,(action,template) in enumerate(zip(ACTIONS,patterns)):
                    subject = SUBJECTS[(i+3*j+int(code=="Mixed2"))%10 if split=="development" else 10+i%3][lang=="Hindi"]
                    term = subject if "{}" in template and action!="calculate" else ""
                    operand = f"{7+j+i} + {2+j}" if split=="development" else "23 + 6"
                    ref = template.format(term or operand)
                    if split=="development" and j and action in ("pause","resume","example","language"):
                        ref = (["","Please ","Could you "][j] if lang=="English" else
                               ["","कृपया ","अभी "][j] if lang=="Hindi" else ["","Please ","Ab "][j]) + ref
                    yield dict(split=split,language=lang,action=action,term=term,reference=ref,
                               operand=operand if action=="calculate" else "")


def normalize(s):
    return " ".join(re.sub(r"[.,?!।]"," ",s.casefold()).split())


def route(s):
    if not s or ConversationWindow().clarify_spoken_goal(s):
        return "clarify",""
    call=parse_call(s,lesson=True)
    if call:
        goal=learning_goal(s) if call.name in ("notes","learn") else None
        return call.name,normalize(goal.subject if goal else call.argument)
    return "dialogue", normalize(s)


def check(case,text):
    action,arg=route(text)
    term=case["term"]
    target=case["action"]
    keyword=normalize(term) in normalize(text) if term else None
    if target in ("define","correct"):
        # A general chat route cannot establish comprehension. Require the entire utterance.
        success=action=="dialogue" and normalize(text)==normalize(case["reference"])
    elif target=="language":
        success=action==target and arg==normalize(case["target_language"])
    elif target=="calculate":
        success=action==target and arg.replace(" ","")==case["operand"].replace(" ","")
    else:
        success=action==target and (not term or normalize(term)==arg)
    dev=bool(re.search("[ऀ-ॿ]",text))
    latin=bool(re.search("[a-z]",text,re.I))
    script=dev if case["language"]=="Hindi" else latin and not dev
    return dict(route=action,argument=arg,correct=success,keyword=keyword,script=script,
                clarify=action=="clarify",wrong_action=not success and action not in ("clarify","dialogue"))


def run(folder):
    folder.mkdir(exist_ok=False)
    cases=list(dataset())
    for row in cases:
        if row["action"]=="language":
            q=row["reference"].lower()
            row["target_language"]=("Hinglish" if "hinglish" in q else "English" if "english" in q or "अंग्रेजी" in q else "Hindi")
    (folder/"manifest.json").write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding="utf8")
    synth=Synthesizer(get_data_dir()/"voices")
    recognizer=Recognizer()
    with (folder/"rows.jsonl").open("x",encoding="utf8") as log:
        for row in cases:
            ref=row["reference"]
            clip=synth.wav(ref)
            start=time.perf_counter()
            try:
                text=recognizer.transcribe(clip,{"English":"en","Hindi":"hi","Hinglish":"mixed"}[row["language"]])
                error=None
            except RuntimeError as exc:
                text,error="",type(exc).__name__
            print(json.dumps(dict(**row,seconds=time.perf_counter()-start,asr=text,error=error,
                  sha256=hashlib.sha256(clip).hexdigest(),typed=check(row,ref),speech=check(row,text))),file=log,flush=True)
    summarize(folder)


def summarize(folder):
    data=[json.loads(s) for s in (folder/"rows.jsonl").read_text().splitlines()]
    result=[]
    for split in ("development","reserved"):
        for lang in ("English","Hindi","Hinglish"):
            rows=[r for r in data if (r["split"],r["language"])==(split,lang)]
            if not rows:
                continue
            for mode in ("typed","speech"):
                result.append(dict(split=split,language=lang,mode=mode,n=len(rows),
                    median_s=statistics.median(r["seconds"] for r in rows) if mode=="speech" else None,
                    keywords=sum(r[mode]["keyword"] is not None for r in rows),
                    **{k:sum(bool(r[mode][k]) for r in rows) for k in ("correct","script","clarify","wrong_action","keyword")}))
    (folder/"summary.json").write_text(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]))
