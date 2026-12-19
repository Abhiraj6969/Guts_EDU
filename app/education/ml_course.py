"""Subject 01. Local reference curriculum, with separate writing and speaking records."""

import re
from dataclasses import dataclass
from functools import lru_cache
from statistics import linear_regression

MODULES = (
    "Introduction to Machine Learning",
    "Types of Machine Learning",
    "Data preprocessing",
    "Mathematics for ML",
    "Linear regression",
    "Logistic regression",
    "K-Nearest Neighbors",
    "Decision trees",
    "Random forest",
    "Support Vector Machine",
    "Naive Bayes",
    "K-means clustering",
    "Principal Component Analysis",
    "Model evaluation",
    "Overfitting and underfitting",
    "Feature engineering",
    "Hyperparameter tuning",
    "Ensemble learning",
    "Practical ML with Python",
    "End-to-end ML projects",
)

DATA = ((1, 30), (2, 40), (3, 50), (4, 60), (5, 70))
LINE = linear_regression(*zip(*DATA, strict=True))


def predict(hours):
    if type(hours) is not int or not 0 <= hours <= 8:
        raise ValueError("Choose a whole number from zero to eight.")
    return round(LINE.slope * hours + LINE.intercept)


CODE = (
    "from sklearn.linear_model import LinearRegression",
    "X = [[1], [2], [3], [4], [5]]",
    "y = [30, 40, 50, 60, 70]",
    "model = LinearRegression()",
    "model.fit(X, y)",
    "prediction = model.predict([[6]])",
    "print(prediction)",
)
TERMS = (
    ("Dataset", "A collection of observations."),
    ("Feature", "An input property, such as study hours."),
    ("Label", "The target value in a supervised example."),
    ("Algorithm", "The procedure that learns a relationship."),
    ("Model", "The representation fitted by the algorithm."),
    ("Training", "Learning model parameters from data."),
    ("Testing", "Evaluating on held-out observations."),
    ("Prediction", "A model output, such as estimated marks."),
    ("Inference", "Using a fitted model to produce outputs."),
)


@dataclass(frozen=True)
class Lesson:
    title: str
    definition: str
    why: str
    example: str
    mistake: str
    advanced: str
    question: str
    retry: str
    alternate: str


LESSONS = (
    Lesson(
        "What is machine learning?",
        "Machine learning is a branch of artificial intelligence in which systems learn patterns from data to improve at a task without a separate rule for every situation.",
        "A single rule about ear shape fails for many breeds. In supervised classification, each training photo comes with a label. The algorithm adjusts a model using those examples. We then check how well it generalizes to unseen photos.",
        "Imagine two folders of labelled cat and dog photos. Reserve some images before training. Compare each prediction on the reserved images with the real label.",
        "A learned pattern does not imply human reasoning or guarantee a correct prediction.",
        "Check whether backgrounds predict the labels. Test with cats and dogs in unfamiliar settings to detect this shortcut.",
        "Where does the model learn its patterns from?",
        "What did we give the model to learn from before showing a new photo?",
        "Think of sorting fruit. Seeing many named apples and pears gives you examples to compare. The model uses numerical patterns in those examples.",
    ),
    Lesson(
        "Rules and learning",
        "Traditional programs apply specified rules. Supervised learning uses labelled examples to fit a prediction rule.",
        "Developers still choose a learning method and data. What changes is how the decision rule is obtained. Use explicit rules for exact arithmetic and learned patterns for variable examples.",
        "A calculator follows the addition rule. A spam classifier can learn from messages marked spam or legitimate.",
        "ML still uses code. A fitted model can also behave deterministically.",
        "Compare a fixed keyword filter and a learned classifier on the same unseen messages. Count both missed spam and incorrectly blocked mail.",
        "Which approach learns from labelled examples?",
        "Which approach could learn a spam filter from labelled mail?",
        "A recipe tells you exactly what to do. Learning from tasting many labelled dishes is closer to supervised learning.",
    ),
    Lesson(
        "The vocabulary of a prediction",
        "A supervised dataset pairs input features with target labels. Training fits a model and inference applies it.",
        "Each row represents an observation. Match the feature and label in the same row. Test on data kept separate from fitting and model selection.",
        "Study hours are available before the exam. The marks are the target. In a new row the model receives only the hours.",
        "Using the true exam score as an input to predict itself leaks the answer.",
        "Fit preprocessing only on the training split. Keep a separate final test set after tuning.",
        "In our marks example, what is the feature?",
        "What input do we know before the exam?",
        "A thermometer reading can help predict ice cream sales. The reading is a feature and sales are the target.",
    ),
    Lesson(
        "Predict marks from study hours",
        "Linear regression fits a straight line to predict a numerical target. Here x is hours and y is estimated marks.",
        "Each extra hour in the illustrative data adds ten marks. Subtract ten from the first score to get the intercept, twenty. The fitted line is y = 10x + 20.",
        "At six hours, y = 10 × 6 + 20 = 80. Six is outside the training range of one to five hours. This is extrapolation.",
        "The line describes invented examples. It does not establish that studying an extra hour causes a ten-mark gain.",
        "Least squares minimizes the sum of squared residuals. All five training residuals are zero here. Test error remains unknown.",
        "What does this line predict at six hours?",
        "Start with twenty and add six groups of ten. What is the total?",
        "Think of a starting balance of twenty and six deposits of ten each. The starting balance is the intercept.",
    ),
    Lesson(
        "Your first Python model",
        "LinearRegression.fit estimates coefficients from paired rows. predict uses those coefficients on new rows.",
        "Install scikit-learn in your Python environment. X has five rows and one feature. The single nested row for six hours has the same feature count.",
        "\n".join(CODE) + "\n# Output: [80.]",
        "Creating the object does not train it. Call fit before predict. Do not retrain on the test set.",
        "Inspect model.coef_ and model.intercept_. They should be approximately ten and twenty. predict returns an array with one output per input row.",
        "Which method learns the coefficients?",
        "Which method uses both X and y during training?",
        "Think of fit as drawing the line through the training points. Predict reads a height from that line without redrawing it.",
    ),
)


def matches(title):
    return bool(
        re.fullmatch(
            r"(?:(?:module\s*)?1[.:\s-]*)?(?:(?:an )?(?:introduction to|intro to|basics of|what is) )?(?:machine learning|ml)(?: basics| for beginners)?",
            title.strip(" .?").casefold(),
        )
    )


def introductory(subject, title):
    return matches(title) or (
        matches(subject)
        and title.strip(" .").casefold() in {"1", "module 1", "basics", "introduction", "introduction to ml"}
    )


def pages(session):
    from app.cognition.classroom_v6 import Page

    result = []
    for i, r in enumerate(LESSONS):
        explanation = r.why
        if re.search("advanced|postgraduate|intermediate", session.level, re.IGNORECASE):
            explanation += "\n" + r.advanced
        if re.search("advanced|postgraduate", session.level, re.IGNORECASE):
            explanation += (
                "\nChallenge — "
                + (
                    "Design a test for a classifier that may rely on photo backgrounds.",
                    "When would a deterministic rule outperform a fitted classifier?",
                    "Which fields could leak the outcome into training?",
                    "Why does zero training error tell us little about extrapolation?",
                    "Describe how you would evaluate the model on independent observations.",
                )[i]
            )
        if session.mode == "Overview":
            explanation = r.why.split(". ")[0].rstrip(".") + "."
        result.append(
            Page(
                f"1.{i + 1}   {r.title}",
                r.definition,
                explanation,
                r.example,
                r.mistake,
                r.question,
                "",
                r.alternate,
                "GUTS ML reference lesson · illustrative data"
                if i >= 3
                else "GUTS ML reference lesson · Module 1",
                objective=r.title,
                ml_unit=i + 1,
                flow="Label photos → Fit a model → Predict a new image → Check against its label"
                if i == 0
                else "",
            )
        )
    return result


# English, Hindi, Hinglish. Each pipe marks an interruptible teaching step.
TALKS = (
    (
        "Imagine teaching a computer to tell cats from dogs. Would a rule about ears work for every breed?|Instead, show it many photos labelled cat or dog. Training finds useful patterns in those examples.|Now show a new photo. The model predicts a label. It can still be wrong.",
        "सोचिए, हमें कंप्यूटर को बिल्ली और कुत्ते में फ़र्क करना सिखाना है। क्या कान देखकर हर बार सही जवाब मिलेगा?|हम उसे बहुत सी तस्वीरें उनके सही नाम के साथ दिखाते हैं। वह उन उदाहरणों से पैटर्न सीखता है।|अब एक नई तस्वीर दिखाइए। कंप्यूटर अनुमान लगाता है। अनुमान गलत भी हो सकता है।",
        "सोचो, तुम computer को cats और dogs पहचानना सिखा रहे हो। क्या सिर्फ़ कान देखकर हर बार सही जवाब मिलेगा?|हर बिल्ली अलग दिखती है। इसलिए हम model को बहुत सारी labelled images देते हैं। Training में वो इनसे patterns सीखता है।|अब एक नई photo दिखाओ। Model उन्हीं patterns से prediction करता है। इसका मतलब ये नहीं कि वो इंसान की तरह सोचता है।",
    ),
    (
        "A calculator follows a rule you write.|For a spam filter, you can give the algorithm examples of spam and ordinary messages. It learns how to classify new mail.",
        "कैलकुलेटर में हम जोड़ने का नियम लिखते हैं।|अनचाही डाक पहचानने के लिए हम पहले से छाँटे हुए संदेश दिखा सकते हैं। कंप्यूटर इन उदाहरणों से सीखता है।",
        "Calculator में हम जोड़ने का rule खुद लिखते हैं।|Spam पहचानने के लिए हम सही labels वाले emails दिखा सकते हैं। Algorithm उनसे सीखता है कि नई mail को कैसे पहचानें।",
    ),
    (
        "Imagine a row in a spreadsheet. On the left are study hours. On the right are marks.|The hours are the feature. The marks are the label. During inference we give just the hours.",
        "एक तालिका की पंक्ति सोचिए। बाईं तरफ़ पढ़ाई के घंटे और दाईं तरफ़ अंक।|घंटे हमारी जानकारी हैं और अंक वह नतीजा है जिसका हम अनुमान लगाते हैं।",
        "एक table सोचो। एक तरफ़ study hours हैं और दूसरी तरफ़ marks।|Hours हमारा feature है। Marks हमारा label है। नई prediction के लिए हम सिर्फ़ hours देते हैं।",
    ),
    (
        "Look at the five training points. Each step to the right adds ten marks.|The line starts at twenty. For six hours, multiply six by ten and add twenty. That gives eighty.|This is an illustration outside our training range. It cannot predict your actual exam result.",
        "पहले पाँच बिंदु देखिए। हर अगले घंटे पर दस अंक बढ़ते हैं।|शुरुआत बीस से है। छह को दस से गुणा करके बीस जोड़िए। उत्तर अस्सी है।|ये काल्पनिक आँकड़े हैं। ये आपके असली अंक नहीं बताते।",
        "Graph के पाँच training points देखो। एक घंटा बढ़ाने पर दस marks बढ़ रहे हैं।|शुरुआत बीस से है। छह घंटे के लिए छह गुना दस, फिर बीस जोड़ो। यानी अस्सी marks।|ये सिर्फ़ example है। इससे तुम्हारे असली marks तय नहीं होते।",
    ),
    (
        "Import the linear regression class.|Store each study time in its own row.|Keep the marks in exactly the same order.|Create an empty model.|Fit learns the slope and starting value from the paired rows.|Predict uses the fitted line for a new six hour input.|Print shows an array containing eighty.",
        "पहले रैखिक प्रतिगमन की विधि लाते हैं।|हर पंक्ति में पढ़ाई के घंटे रखिए।|उसी क्रम में अंक रखिए।|अब मॉडल बनाइए।|फ़िट इन जोड़ियों से रेखा सीखता है।|प्रेडिक्ट उसी रेखा से छह घंटे के अंक बताता है।|अंत में अस्सी दिखाई देता है।",
        "पहले Linear Regression की class import करो।|हर row में एक student के hours रखो।|उसी order में marks रखो।|अब model बनाओ। अभी इसने कुछ सीखा नहीं है।|Fit को hours और marks दोनों मिलते हैं। इससे model line सीखता है।|Predict उसी line पर छह घंटे के लिए marks निकालता है। ये दोबारा training नहीं करता।|Print करने पर हमें अस्सी मिलता है।",
    ),
)
QUESTIONS = (
    ("मॉडल किससे सीखता है?", "Model patterns कहाँ से सीखता है?"),
    ("कौन सी विधि सही उत्तर वाले उदाहरणों से सीखती है?", "Labelled examples से कौन सी approach सीखती है?"),
    ("परीक्षा से पहले हमें क्या पता है?", "Marks वाले example में feature क्या है?"),
    ("छह घंटे पर कितने अंक मिलेंगे?", "छह घंटे के लिए कितने marks predict होंगे?"),
    ("कौन सी विधि रेखा सीखती है?", "कौन सा method training करता है?"),
)


def segments(unit, language):
    return TALKS[unit - 1][("English", "Hindi", "Hinglish").index(language)].split("|")


@lru_cache(maxsize=1)
def reusable():
    return frozenset(t for row in TALKS for lang in row for t in lang.split("|"))


@lru_cache(maxsize=1)
def pacing():
    return {
        line: (0.58 if i >= 4 else 0.76)
        for i, row in enumerate(TALKS, 1)
        for talk in row
        for line in talk.split("|")
    }
