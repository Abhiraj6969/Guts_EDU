"""Hinglish wording for the same seven neural-network learning objectives."""

from dataclasses import replace
from app.education.verified_lessons import NN, AI

# skill, definition, explanation, example, recall, accepted, partial, misconception
ROWS = (
    (
        "inputs",
        "Input किसी example की measured feature है।",
        "Network को prediction के लिए numbers देते हैं।",
        "Image के एक pixel की brightness एक input हो सकती है।",
        "Network के लिए एक input का example दो।",
        "pixel ki brightness|pixel की brightness|एक pixel की brightness|कमरे का temperature",
        "एक picture|photo",
        "final prediction",
    ),
    (
        "weights",
        "Weight बताता है कि एक input का contribution कितना है।",
        "Input को उसके weight से multiply करते हैं।",
        "Input 3 और weight 2 हो तो contribution 6 है।",
        "Weight neuron के output पर कैसे असर डालता है?",
        "input ko scale karta hai|input को scale करता है|input ko multiply karta hai",
        "training में weight बदलता है",
        "constant जोड़ता है",
    ),
    (
        "bias",
        "Bias एक trainable additive offset है।",
        "Weighted inputs का sum लेने के बाद इसे जोड़ते हैं।",
        "6 में bias 1 जोड़ने पर 7 मिलता है।",
        "Bias weighted inputs में क्या जोड़ता है?",
        "ek constant|एक constant|एक offset",
        "एक number",
        "एक multiplier",
    ),
    (
        "weighted-sum",
        "Activation से पहले weighted inputs और bias जोड़ते हैं।",
        "एक input हो तो input × weight + bias निकालो।",
        "Input 3, weight 2 और bias 1 के लिए 3 × 2 + 1 = 7।",
        "Input 3, weight 2 और bias 1 पर activation से पहले कितना मिलेगा?",
        "सात|saat",
        "bias से पहले 6",
        "आठ",
    ),
    (
        "training",
        "Supervised training में training labels से weights update होते हैं।",
        "Training का लक्ष्य समय के साथ loss कम करना है। हर update से अगला prediction बेहतर होना ज़रूरी नहीं है।",
        "Image classification में pixel brightness एक input है और cat जैसी class उसका label है।",
        "Weights update करने के लिए labels किस set से आते हैं?",
        "training set se|training set से|training examples से",
        "labeled examples से",
        "test set से|test set se",
    ),
    (
        "testing",
        "Final testing में model के weights fixed रहते हैं।",
        "Validation data से model चुन सकते हैं। Final test के लिए उसे freeze करते हैं।",
        "Training से अलग रखी गई images पर अब performance मापो।",
        "Final testing में weights का क्या होता है?",
        "fixed rehte hain|fixed रहते हैं|बदलते नहीं हैं",
        "performance मापते हैं",
        "update होते हैं|update hote hain",
    ),
    (
        "generalization",
        "Generalization का मतलब है नए examples पर अच्छा perform करना।",
        "सिर्फ training answers सही होना काफी नहीं है।",
        "नई image पर सही prediction इसका एक संकेत है।",
        "Generalization का क्या मतलब है?",
        "naye examples par achha perform karna|नए examples पर अच्छा perform करना",
        "patterns सीखना",
        "training answers याद करना",
    ),
)


def make_spec():
    local = []
    for c, (skill, definition, explanation, example, q, yes, part, no) in zip(NN.concepts, ROWS, strict=True):
        if c.skill != skill:
            raise ValueError("Localized curriculum skill mismatch")
        local.append(
            replace(
                c,
                definition=definition,
                explanation=explanation,
                example=example,
                question=q,
                alternatives=c.alternatives + tuple(yes.split("|")),
                partial=c.partial + tuple(part.split("|")),
                misconceptions=c.misconceptions + tuple(no.split("|")),
            )
        )
    steps = (
        "Input features मापो।",
        "हर feature को उसके weight से multiply करो।",
        "Bias जोड़ो और activation लगाओ।",
        "Training labels से prediction का error निकालकर weights update करो।",
        "Validation से model चुनकर weights freeze करो।",
        "Held-out test examples पर weights बदले बिना performance मापो।",
    )
    return replace(
        NN,
        title="Neural networks की शुरुआत",
        concepts=tuple(local),
        flow=tuple((key, step) for (key, _), step in zip(NN.flow, steps, strict=True)),
    )


HINGLISH_NN = make_spec()


def introductory_ai():
    rows = (
        ("AI systems prediction, reasoning ya decision jaise kaam karte hain.",
         "Fruit photo se uska naam predict karna ek classification task hai.",
         "Sirf red colour se apple aur tomato mein farak karna mushkil hai.",
         "Fruit classifier kya predict karega?", "fruit ka naam"),
        ("Machine learning AI ka ek hissa hai jo data se patterns seekhta hai.",
         "Supervised learning mein photo ke saath sahi answer dete hain. Is answer ko label kehte hain.",
         "Banana ki photo ka label banana hai.", "Banana ki photo ka label kya hai?", "banana"),
        ("Feature example ki ek property hai jo prediction mein kaam aati hai.",
         "Lemon aur banana dono yellow ho sakte hain. Shape se unka farak samajh sakte hain.",
         "Width aur height bhi features hain.", "Colour ke alawa ek feature batao.", "shape"),
        ("Testing ke liye training se alag photos rakho.",
         "Wahi photos dobara dikhane se yaad kiye hue answers bhi sahi lag sakte hain.",
         "Banana aur lemon ki nayi photos par model check karo.", "Testing mein kaunsi photos loge?", "nayi photos"),
        ("Accuracy ka matlab hai total predictions mein se kitni sahi hain.",
         "Sahi predictions ko total predictions se divide karo. Percentage ke liye 100 se multiply karo.",
         "10 mein se 8 sahi hain toh 8 / 10 = 0.8, yaani 80%.", "10 mein se 8 sahi hain toh accuracy kitni hai?", "80%"),
    )
    return replace(AI, concepts=tuple(
        replace(c, definition=d, explanation=e, example=x, question=q, alternatives=(*c.alternatives, answer))
        for c, (d, e, x, q, answer) in zip(AI.concepts, rows, strict=True)))


HINGLISH_AI = introductory_ai()
