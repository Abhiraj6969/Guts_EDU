"""Bounded relation checks for the five introductory objectives."""

import re

from app.education.assessment import normalize

RIGHT = (
    r"(?:the )?(?:model |machine learning |it )?(?:learns? (?:patterns? )?from |from )?(?:the )?(?:training (?:data|examples|set|images)|data|labelled (?:images|examples|photos)|labeled (?:images|examples|photos)|examples|dataset|डेटा|उदाहरणों)(?: se| से)?",
    r"(?:supervised )?(?:machine learning|ml|मशीन लर्निंग)(?: learns? from (?:labeled |labelled )?examples)?",
    r"(?:the )?(?:input|feature) (?:is|was) (?:the )?(?:study hours|hours studied)|(?:study hours|hours studied|hours of study|hours spent studying|hours|study time|पढ़ाई के घंटे)(?: (?:is|are) (?:the )?(?:input|feature))?",
    r"(?:it predicts |the answer is )?(?:80(?:\.0+)?|eighty|अस्सी)(?: marks|/100| अंक)?",
    r"(?:model\.)?fit(?:\(\)|\(x, ?y\))?(?: (?:learns|fits|trains)(?: the (?:model|coefficients))?)?",
)
WRONG = (
    r"(?:handwritten rules|fixed rules|manual rules|rules|test data|test set|human thinking|it thinks like a human)",
    r"(?:traditional programming|fixed rules|calculator|manual rules|rule based programming)",
    r"(?:marks|score|exam score|label|grades|the feature is marks)",
    r"(?:\d+(?:\.\d+)?(?: marks|/100)?|sixty|seventy|ninety)",
    r"(?:(?:model\.)?(?:predict|print|transform|score)(?:\(\))?|linearregression)",
)
PARTIAL = (
    "images|photos|examples of animals",
    "learning|a model",
    "time|study",
    "10 ?[×*] ?6|60 ?[+] ?20",
    "training|train",
)


def grade(unit, text):
    s = normalize(text)
    for prefix in ("i think ", "my answer is ", "the answer is "):
        s = s.removeprefix(prefix)
    i = unit - 1
    if unit == 2 and s in (
        "supervised learning",
        "supervised",
        "supervised ml",
        "supervised machine learning",
    ):
        return "correct"
    if re.search(r"\b(?:maybe|unsure|perhaps|or|but|shayad)\b", s):
        return "uncertain"
    s = re.sub(r"\b(?:learns|trains) on\b", "learns from", s)
    s = re.sub(
        r"^(?:it|the model|a model|model) (?:can )?(?:learns?|gets?) (?:its |the )?patterns from ", "", s
    )
    s = re.sub(r"^(?:our |the )?(?:model |machine learning )?(?:learns?|trains?) from ", "", s)
    s = re.sub(r"^(?:the |our )?(?:feature|input) (?:here )?is (?:the )?", "", s) if unit == 3 else s
    s = (
        re.sub(r"^(?:the |our )?(?:predicted )?(?:marks|prediction|output|score) (?:is|are|will be) ", "", s)
        if unit == 4
        else s
    )
    s = re.sub(r"^(?:we use |the method is |call )(?:the )?", "", s) if unit == 5 else s
    s = s.replace("training dataset", "training data").replace(
        "labelled training examples", "training examples"
    )
    if unit == 1 and re.fullmatch(r"(?:model )?(?:training )?data se (?:seekhta|sikhta) hai", s):
        return "correct"
    if unit == 5 and re.fullmatch(
        r"(?:model\.)?fit(?:\(\))? (?:learns|estimates|updates) (?:the )?(?:parameters|weights|slope and intercept)",
        s,
    ):
        return "correct"
    if re.fullmatch(RIGHT[i], s):
        return "correct"
    if re.fullmatch(WRONG[i], s) or (s.startswith("not ") and re.fullmatch(RIGHT[i], s[4:])):
        return "incorrect"
    if re.fullmatch(PARTIAL[i], s):
        return "partial"
    return "uncertain"


REVIEW = (
    "Use the training examples to learn. Reserve the test set for checking afterwards.",
    "With supervised learning, labels guide fitting. A calculator follows the given rules.",
    "Hours are the input. Marks are the target we want to predict.",
    "The starting value is twenty. Add ten for each hour, including the sixth.",
    "Fit learns the coefficients. Predict uses them without fitting again.",
)
HINTS = (
    "सीखने के लिए पहले से नाम वाली तस्वीरें दिखाते हैं। नई तस्वीरें बाद में जाँच के लिए रखते हैं।",
    "कैलकुलेटर को हम नियम देते हैं। दूसरी विधि में हम सही उत्तर वाले उदाहरण दिखाते हैं।",
    "परीक्षा से पहले पढ़ाई के घंटे पता हैं। अंकों का हम अनुमान लगाते हैं।",
    "बीस से शुरू कीजिए। हर घंटे के लिए दस जोड़िए।",
    "फ़िट रेखा सीखता है। प्रेडिक्ट उसी रेखा को इस्तेमाल करता है।",
)
RETRY = (
    "किस जानकारी से सीखना शुरू किया था?",
    "कौन सी विधि उदाहरणों से सीखती है?",
    "पहले से कौन सी जानकारी मिलती है?",
    "बीस और छह बार दस मिलाकर कितने हुए?",
    "सीखने के लिए किस विधि को दोनों कॉलम मिलते हैं?",
)
