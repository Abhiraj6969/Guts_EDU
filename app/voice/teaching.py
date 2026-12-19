"""Speech-only transformations. Keep the notebook and transcript intact."""

import re
from dataclasses import dataclass

WORDS = dict(
    pair.split(":")
    for pair in [
        "samajh:समझ",
        "aaya:आया",
        "ya:या",
        "ek:एक",
        "aur:और",
        "dekhein:देखें",
        "kya:क्या",
        "aap:आप",
        "apna:अपना",
        "sabko:सबको",
        "denge:देंगे",
        "nahi:नहीं",
        "sirf:सिर्फ",
        "aapko:आपको",
        "pata:पता",
        "hona:होना",
        "chahiye:चाहिए",
        "agar:अगर",
        "toh:तो",
        "hote:होते",
        "ki:की",
        "ho:हो",
        "sakti:सकती",
        "hai:है",
        "hain:हैं",
        "mein:में",
        "farak:फ़र्क़",
        "ruko:रुको",
        "pehle:पहले",
        "chhota:छोटा",
        "lete:लेते",
        "kar:कर",
        "rahe:रहे",
        "usmein:उसमें",
        "kisi:किसी",
        "ka:का",
        "ko:को",
        "ke:के",
        "liye:लिए",
        "se:से",
        "par:पर",
        "dekho:देखो",
        "socho:सोचो",
        "badla:बदला",
        "kuch:कुछ",
        "isliye:इसलिए",
        "yahaan:यहाँ",
        "yeh:ये",
        "ye:ये",
        "woh:वो",
        "matlab:मतलब",
        "jab:जब",
        "kaise:कैसे",
        "kyon:क्यों",
        "kyun:क्यों",
        "haan:हाँ",
        "batao:बताओ",
        "phir:फिर",
        "bhi:भी",
        "hum:हम",
        "aage:आगे",
        "laao:लाओ",
        "alag:अलग",
        "ghatao:घटाओ",
        "hoga:होगा",
        "badli:बदली",
        "isi:इसी",
        "sawaal:सवाल",
        "slide:स्लाइड",
        "kaunsa:कौनसा",
        "check:चेक",
        "karenge:करेंगे",
        "diagram:डायग्राम",
    ]
)
TERMS = {
    "vapour":"वेपर", "water":"वॉटर", "drops":"ड्रॉप्स","heat":"हीट",
    "openings":"ओपनिंग्स", "transpiration":"ट्रान्सपिरेशन", "melting":"मेल्टिंग",
    "evaporation":"इवैपोरेशन", "condensation":"कॉन्डेन्सेशन", "precipitation":"प्रिसिपिटेशन",
    "infiltration":"इनफ़िल्ट्रेशन", "runoff":"रन ऑफ़", "sublimation":"सब्लिमेशन",
    "neural":"न्यूरल", "network":"नेटवर्क", "weight":"वेट", "bias":"बायस",
    "input":"इनपुट", "output":"आउटपुट", "algorithm":"ऐल्गोरिदम", "dataset":"डेटासेट",
    "CPU": "सी पी यू",
    "RAM": "आर ए एम",
    "CIA": "सी आई ए",
    "AI": "ए आई",
    "ML": "एम एल",
    "IP": "आई पी",
    "password": "पासवर्ड",
    "example": "एग्ज़ाम्पल",
    "value": "वैल्यू",
    "photo": "फ़ोटो",
    "share": "शेयर",
    "private": "प्राइवेट",
    "information": "इन्फ़ॉर्मेशन",
    "Netizen": "नेटिज़न",
    "internet": "इंटरनेट",
    "Class": "क्लास",
    "consent": "कन्सेन्ट",
    "permission": "परमिशन",
    "model": "मॉडल", "Model":"मॉडल", "patterns":"पैटर्न्स", "images":"इमेजेज़",
    "training":"ट्रेनिंग", "Training":"ट्रेनिंग", "prediction":"प्रेडिक्शन",
    "feature":"फ़ीचर", "label":"लेबल", "labelled":"लेबल्ड", "marks":"मार्क्स",
    "Predict":"प्रेडिक्ट", "Fit":"फ़िट", "Graph":"ग्राफ़", "hours":"आवर्स",
    "computer":"कंप्यूटर", "cats":"कैट्स", "dogs":"डॉग्स", "Linear":"लीनियर",
    "Regression":"रिग्रेशन", "Python":"पाइथन", "Machine":"मशीन", "Learning":"लर्निंग",
    "class":"क्लास", "Print":"प्रिंट", "method":"मेथड",
}
ROMAN = re.compile(
    r"\b(samajh|kya|aap|aapko|nahi|chahiye|agar|toh|mein|hain|hai|socho|pehle|hoga|ghatao|dekho|sawaal|haan|ruko)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Utterance:
    text: str
    style: str
    pace: float
    hindi: bool


def plan(text):
    from app.education.ml_course import pacing
    lesson_rate=pacing().get(text)
    protected = []

    def hold(match):
        protected.append(match[0])
        return chr(0xE000 + len(protected) - 1)

    text = re.sub(r"https?://\S+|\x60[^\x60]+\x60|\b\w+\([^()]*\)", hold, text)
    mixed = bool(re.search(r"[\u0900-\u097f]", text) or ROMAN.search(text))
    if mixed:
        text = re.sub(r"[A-Za-z]+", lambda m: TERMS.get(m[0], TERMS.get(m[0].lower(),WORDS.get(m[0].lower(), m[0]))), text)
    else:
        text = re.sub(r"\b(CPU|CIA|AI|ML|IP)\b", lambda m: " ".join(m[0]), text)
    math = bool(re.search(r"[²³=×÷]", text))
    for sign, en, hi in [
        ("²", "squared", "स्क्वेयर"),
        ("³", "cubed", "क्यूब"),
        ("=", "equals", "बराबर"),
        ("×", "times", "गुना"),
        ("÷", "divided by", "बटा"),
    ]:
        text = text.replace(sign, " " + (hi if mixed else en) + " ")
    if mixed:
        text = re.sub(r"\bx\b", "एक्स", text)
    style = (
        "calculation"
        if math
        else "question"
        if text.endswith("?")
        else "patient"
        if re.search("फिर|धीरे|try again", text, re.IGNORECASE)
        else "explain"
    )
    if protected:
        for i, value in enumerate(protected):
            text = text.replace(chr(0xE000 + i), value)
    return Utterance(
        " ".join(text.split()),
        style,
        lesson_rate or {"calculation": 0.90, "question": 0.96, "patient": 0.92}.get(style, 1.0),
        mixed,
    )


def netizen(p):
    return p.section_start and bool(re.search(r"\bnetizens?\b", p.title.split(" · ")[0], re.IGNORECASE))


def explain_photo(attempt):
    return (
        "Netizen यानी ऐसा इंसान जो internet पर दूसरों से जुड़ता है। अब diagram देखिए। Class की photo पोस्ट करने से पहले, उसमें दिख रहे हर दोस्त से permission लेना क्यों ज़रूरी है?",
        "मान लीजिए किसी ने आपकी photo बिना पूछे डाल दी। आपको कैसा लगेगा? इसी वजह से एक ज़िम्मेदार Netizen पहले consent लेता है।",
        "एक छोटा सा फैसला लेते हैं। तीन दोस्तों में से दो ने हाँ कहा, एक ने मना किया। अब हम उस photo को private रखेंगे।",
    )[attempt]


def grounded_explanation(page):
    """Only use a reviewed analogy when the slide actually states its premise."""
    meaning = (page.definition + " " + page.explanation).casefold()
    if "netizen" in meaning and re.search("responsib|protect|security", meaning):
        return "एक Netizen की ज़िम्मेदारी अपनी और दूसरों की information सुरक्षित रखना भी है। मान लीजिए class की list में सबके phone numbers हैं। उसे public group में भेजने से पहले सोचिए, क्या सबने इसकी permission दी है?"
    if "uniform motion" in meaning and "speed" in meaning:
        return "सीधी सड़क पर एक कार हर second में दो मीटर चलती है और उसकी speed नहीं बदलती। पाँच second बाद वो दस मीटर चल चुकी होगी। इसी तरह हम uniform motion समझ सकते हैं।"
    if "glacier" in meaning and "weight" in meaning and "mov" in meaning:
        return "Glacier की बर्फ़ अपने ही वज़न की वजह से धीरे धीरे खिसकती है। दूर से वो स्थिर दिख सकती है, लेकिन लंबे समय में उसकी position बदलती है।"
    return ""


def mixed_reply(text):
    return bool(
        re.search("[A-Za-z]{2,}", text)
        and (re.search(r"[\u0900-\u097f]{2,}", text) or len(ROMAN.findall(text)) >= 2)
    )


class TurnBuffer:
    """Adapt live_voice_36.is_goodbye's eight-second join to partial lesson questions."""

    def __init__(self):
        self.pending = None

    def submit(self, text, key, now):
        last, self.pending = self.pending, None
        if last and key == last[0] and 0 <= now - last[1] < 8:
            text = last[2] + " " + text
        if text.casefold().strip(" ,") in (
            "what is",
            "what does",
            "can you explain",
            "mujhe batao",
            "iska matlab",
            "how does",
        ):
            self.pending = (key, now, text)
            return ""
        return text
