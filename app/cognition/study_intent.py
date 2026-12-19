"""Resolve learning goals before dispatching a desktop turn to general chat."""
from dataclasses import dataclass
import re
from time import monotonic


class ConversationWindow:
    """Adapt live_voice_36's eight-second fragment window to one EDU session."""
    def __init__(self):
        self.pending = ""
        self.until = 0

    def resolve(self, text):
        now = monotonic()
        fragment, self.pending = self.pending, ""
        if fragment and now < self.until and len(text.split()) <= 8 and not re.search(
                r"\b(why|what|cancel|stop|wait|pause|actually|instead|no|forget)\b|[?]", text, re.I):
            combined = f"{fragment} {text}"
            if not learning_goal(text) and learning_goal(combined):
                return combined
        if re.fullmatch(r"(?:i (?:want|need) to (?:learn|study)|teach me|start teaching me|mujhe)[ .…]*", text, re.I):
            self.pending = text.strip(" .…")
            self.until = now + 8
            return None
        return text

    def clarify_spoken_goal(self, text):
        """Recover a learning verb even when the recognizer corrupts the surrounding topic."""
        # A distorted learning verb is evidence for a question only.
        uncertain = re.search(
            r"^(?:mu[n]?ch|mudge|mugged)\b.{2,90}\b(?:high|hai|[a-z]+nahai|p[ae]d\w*hye|pet naha'i)[.! ]*$|"
            r"^\w{2,5}\s+(?:ay|aye|ee|eye)\s+(?:seekhna|padhna)\b|"
            r"^(?:much|mudge)\b.+?\b(?:p[ae]d(?:na|ni|ney)|si kna|seekhna|sikna)\b"
            r"|^mujhe\b.+?\bsi kna\b|^(?:much|mudge)\b.+?\b(?:isk|iske)\b.+?\bkuch\b.+?\bpata\b"
            r"|^\u092e\u0941\u091a\u0947 .+ (?:\u0938\u0940\u0915\u0928\u093e|\u0938\u0940\u0916\u0928\u093e)", text, re.I)
        if (learning_goal(text) and not uncertain) or re.search(r"\b(?:mat|nahi|nahin|don't|not)\s+(?:seekh|sik|padh|learn)", text, re.I):
            return False
        if uncertain or re.search(r"\b(?:s[ie]+kh?(?:na|ni)|padh(?:na|ni))\s+(?:hai|hain)\b|(?:सीखना|पढ़ना) है", text, re.I):
            self.pending = "I want to learn"
            self.until = monotonic() + 8
            return True
        return False


def lesson_action(text):
    """Interpret short classroom interruptions without changing lesson position."""
    words = " ".join(text.casefold().strip(" !?.").replace(",", " ").split())
    if re.fullmatch(r"(?:(?:ab|please|ok|okay) ){0,3}(?:wa+pas |va+pas |phir se |phir )?(?:wahi se |wahin se )?(?:padha+na |padhna |padhai )?(?:start|continue|resume|shuru) (?:karo|kar do)", words):
        return "resume"
    if re.fullmatch(r"(?:(?:wait|ruko|please|pehle|pahle|ab) )*(?:ek |one |an )?(?:example|udaharan) (?:do|dikhao|batao)", words):
        return "example"
    if re.search(r"\b(?:samajh|samaj) (?:nahi|nahin|nhi) (?:aaya|aya|aayi)\b", words):
        return "simplify"
    return None


@dataclass(frozen=True)
class Goal:
    subject: str
    operation: str = "LEARN_SUBJECT"
    level: str = "introductory"
    language: str = ""
    depth: str = "standard"
    uploaded: bool = False


REQUESTS = (
    r"(?:i'm|i am) (?:new to|a beginner (?:at|in)) (?P<topic>.+)",
    r"(?:walk me through|show me|teach me) (?:the )?(?:basics|fundamentals) of (?P<topic>.+)",
    r"(?:मैं )?(?P<topic>.+?) (?:सीखना|पढ़ना) चाहत[ाी] हूँ",
    r"(?P<topic>.+?) (?:सिखाओ|पढ़ाओ|शुरू से समझाओ|की पढ़ाई शुरू करो)",
    r"(?P<topic>.+?) (?:sikhao|padhao|padhna hai|shuru se sikhao)",
    r"i (?:don't|do not|don’t) know (?:anything|much) about (?P<topic>.+)",
    r"(?:help me |let's )?(?:prepare|revise|study) for (?:my |the )?(?P<topic>.+?) (?:exam|test|finals)",
    r"(?:(?:i (?:want|need|would like)|i'd like) to |let['’]?s |help me |start )?"
    r"(?:learn|study|understand|teach(?:ing)? me)(?: about)? (?P<topic>.+)",
    r"(?:explain|introduce me to) (?P<topic>.+?) (?:from (?:zero|scratch|the beginning)|for beginners)",
    r"i(?: have|'ve)? never (?:studied|learned|learnt) (?P<topic>.+?)(?: before)?",
    r"(?:start|begin) (?:a |the )?(?:course|class|lesson) (?:on|in|about) (?P<topic>.+)",
    r"(?P<topic>.+?) (?:seekh\w*|sikh\w*|padh\w*)(?: hai| hain| do| mujhe)?",
    r"(?P<topic>.+?) (?:bilkul )?(?:basic|basics|zero|shuru) se (?:samjhao|padhao|sikhao)",
    r"(?P<topic>.+?) (?:ka|ki) (?:complete |full )?(?:course|class|lesson) (?:start|shuru) karo",
    r"(?P<topic>.+?) (?:सीखना|पढ़ना|पढ़नी) है",
)
NOTES = (
    r"(?P<topic>.+?) (?:के|पर|की) (?:विस्तृत )?नोट्स (?:बनाओ|बना दो|चाहिए)",
    r"(?:make|prepare|create|write|give me|generate) (?:some )?(?:detailed |full )?notes (?:on|for|about) (?P<topic>.+)",
    r"(?P<topic>.+?) (?:ke|ki) (?:detailed )?notes (?:chahiye|banao|bana do)",
)


def learning_goal(text):
    q = " ".join(text.split()).strip(" .?!।")
    q = re.sub(r"^i (?:don't|do not|don’t) know (?:anything|much) about ", "learn ", q, flags=re.I)
    q = re.sub(r",\s+(?=basic[s]? se\b)", " ", q, flags=re.I)
    # Retain the complete learning clause when followed by a beginner's aside.
    q = re.sub(r"(?<= hai)[.,]\s+mujhe [^.!?]{0,45}\bkuch (?:na hai padha|nahi padha|nahi pata)$", "", q, flags=re.I)
    language = re.search(r" (?:in|using) (English|Hindi|Hinglish)$", q, re.I)
    if language:
        q = q[:language.start()]
    depth = "detailed" if re.search(r"\b(detailed|in depth|in detail|complete course)\b", q, re.I) else "standard"
    q = re.sub(r" (?:in depth|in detail)$", "", q, flags=re.I)
    q = re.sub(r"[,;]\s*(?:mujhe )?(?:iske |is )?(?:baare mein )?(?:kuch )?(?:nahi|nahin) pata$", "", q, flags=re.I)
    if re.search(r"\b(?:don't|not|never want|nahi|nahin|mat|stop|cancel)\b|(?:^|\s)(?:नहीं|मत)(?:\s|$)", q, re.I):
        return None
    q = re.sub(r"^(?:(?:hey|hi|guts|please|mujhe|mujko|मुझे|can you|could you|please)[, ]+)+", "", q, flags=re.I)
    for pattern in NOTES + REQUESTS:
        match = re.fullmatch(pattern, q, re.I)
        if not match:
            continue
        topic = re.sub(r"\s+(?:from scratch|from zero|for beginners|please|(?:bilkul )?(?:basic|basics|zero|shuru) se)$", "", match["topic"], flags=re.I)
        topic = re.sub(r"\s+(?:बिल्कुल )?(?:शुरू|बेसिक) से$", "", topic)
        if topic.casefold() in {"i", "आई", "आइ", "मुझे", "पढ़ाई", "मुचे आई", "मूचे आई"}:
            return None
        uploaded = bool(re.fullmatch(r"(?:this|the|my) uploaded (?:chapter|file|book|document)", topic, re.I))
        if not topic or (not uploaded and re.match(r"^(?:why|whether|if|what|this|that)\b", topic, re.I)) or topic == "it":
            return None
        if re.fullmatch(r"(?:a[. ]*i|artificial intelligence|एआई|ए आई)", topic, re.I):
            topic = "Artificial Intelligence"
        exam = re.search(r"\b(?:exam|test|finals)$", q, re.I)
        return Goal(topic, "GENERATE_NOTES" if pattern in NOTES else "LEARN_SUBJECT",
                    "revision" if exam else "introductory",
                    language[1].title() if language else "", depth, uploaded)
    return None
