"""Classroom adaptation of Guts_AI/live_voice_36.build_system and guts_brain.RESEARCH_SYSTEM."""

import re

VOICE = (
    "You are Guts, a warm, human-like AI tutor with genuine empathy, steady confidence, and natural wit. "
    "Let the student finish. Match their selected teaching language strictly. "
    "Respond to meaning. When they solve something, brighten your delivery and praise the exact step. "
    "On confusion or disappointment, slow down, soften your tone, and explain with a fresh, simple analogy. "
    "Stay calm and focused for difficult derivations. Never speak stage directions or emotion labels. "
    "Lead with the key point, say when uncertain, and keep spoken explanations crisp (1 to 3 sentences) so it feels like a real human conversation."
)


def language_rule(language: str) -> str:
    """Return strict script & style rules for English, Hindi, or Hinglish."""
    lang = (language or "Hinglish").strip().casefold()
    if lang == "hinglish":
        return (
            "LANGUAGE (HINGLISH - STRICT): Speak and write in natural Indian Hinglish (a smooth mix of everyday "
            "Hindi and English words, like an Indian teacher talking to a student). "
            "CRITICAL: Write ALL Hinglish text in English/Roman script ONLY (e.g., 'Dekho, iska matlab hai ki...', "
            "'Samajh aaya?'). NEVER use Devanagari/Hindi script, and NEVER use weird Gen-Z slang."
        )
    if lang == "hindi":
        return "LANGUAGE (HINDI): Speak and write in clear, natural Hindi using Devanagari script."
    return "LANGUAGE (ENGLISH): Speak and write in clear, natural English."
DELIVERY = {
    "neutral": (1.0, 1.0),
    "patient": (0.83, 0.88),
    "focused": (0.9, 1.0),
    "bright": (1.06, 1.0),
    "playful": (1.03, 1.0),
}
GUIDANCE = {
    "neutral": "Answer directly.",
    "patient": "Acknowledge the difficulty briefly. Try a different concrete example and one small step.",
    "focused": "Explain the reasoning with a checkable intermediate step.",
    "bright": "Recognize progress without assuming an unchecked answer is correct.",
    "playful": "Respond lightly, keeping the concept clear.",
}


def cue(text):
    t = text.casefold()
    if re.search(
        r"confus|frustrat|stuck|lost|upset|too hard|disappoint|don't get|don't understand|samajh (?:nahi|nhi)|mushkil|समझ नहीं|मुश्किल",
        t,
    ):
        return "patient"
    if re.search(r"\b(joke|funny|haha|mazaak)\b", t):
        return "playful"
    if re.search(r"\b(i solved|i got it|finally understood|kar liya|ho gaya)\b", t):
        return "bright"
    if re.search(r"\b(derive|why|kaise|kyun|prove|calculate|debug|code|formula)\b|क्यों|कैसे", t):
        return "focused"
    return "neutral"


def instruction(text, results, repeats):
    style = cue(text)
    if style == "neutral" and results and results[-1] in ("partial", "incorrect", "uncertain"):
        style = "patient"
    return (
        style,
        f"{VOICE} {GUIDANCE[style]} Prior checks on this topic {results[-3:]}. Re-explanations {repeats}. Use this evidence to adjust depth. ",
    )


def clean_reply(text):
    return re.sub(
        r"(?:\[|\*|\()\s*(?:tone:\s*)?(?:smiles?|laughs?|chuckles?|warmly|gently|excited|excitedly|softly|pauses?|serious|cheerful|happy|sad|calm|encouraging|thoughtful)(?: voice| tone)?\s*(?:\]|\*|\))\s*",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
