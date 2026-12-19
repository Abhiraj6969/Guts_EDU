"""Text-only language cues and reference terms, independent of speech recognition."""
import re


LANGUAGES = {"english": "English", "hindi": "Hindi", "hinglish": "Hinglish",
             "हिंदी": "Hindi", "हिन्दी": "Hindi", "अंग्रेजी": "English", "अंग्रेज़ी": "English"}
ORDINALS = {
    "pehla": "first", "pahla": "first", "पहला": "first",
    "dusra": "second", "doosra": "second", "दूसरा": "second",
    "teesra": "third", "तीसरा": "third", "aakhri": "last", "आखिरी": "last",
}


def language_request(q):
    for token, language in LANGUAGES.items():
        if re.search(r"(?:^|\s)(?:into|in|using|to) " + token + r"(?:\s|$)", q) or re.search(
                r"(?:^|\s)" + token + r" (?:mein|me|में)(?:\s|$)", q):
            return language
    if re.search(r"[\u0900-\u097f]", q):
        return "Hindi" if not re.search(r"[a-z]", q) else "Hinglish"
    if len(re.findall(r"\b(?:hai|hain|kya|kaise|karo|samjhao|batao|mein|aur|ab|uska|isko|isi)\b", q)) >= 2:
        return "Hinglish"
    return ""


def reference_terms(q):
    """Canonicalize only routing terms. Keep the actual user message intact."""
    words = []
    for token in q.strip("।").split():
        if token in ORDINALS:
            token = ORDINALS[token]
        elif token in {"ank", "sankhya", "अंक", "संख्या", "मान"}:
            token = "number"
        elif token in {"isko", "ise", "isi", "इसे", "इसको", "यही", "वही"}:
            token = "this"
        elif token in {"udaharan", "उदाहरण"}:
            token = "example"
        elif token in {"dobara", "दोबारा", "फिर"}:
            token = "again"
        words.append(token)
    text = " ".join(words)
    text = re.sub(r"\b(previous|last) (answer|reply|response)\b", "that", text)
    text = re.sub(r"\bek aur (example|numerical)\b", "another example", text)
    text = re.sub(r"(?:pichh?la|pehle wala|पिछला) (?:example|udaharan|उदाहरण)", "previous example", text)
    text = re.sub(r"(?:ye|yeh|यह) (?:mere |मेरे )?(?:notes|नोट्स) (?:mein|me|में) (?:kahan hai|कहाँ है)", "where is this in my notes", text)
    return text


def comparison_request(q, skills):
    words = set(q.split())
    terms = {w for skill in skills for w in skill.split("-")}
    return bool(words & {"farak", "fark", "antar", "difference"} and
                words <= terms | {"weight", "input",
                          "aur", "mein", "me", "ka", "kya", "hai", "batao", "samjhao",
                          "farak", "fark", "antar", "difference", "between", "and"})
