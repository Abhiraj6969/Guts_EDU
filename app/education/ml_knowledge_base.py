"""ML Knowledge Base - Hierarchical subject structure with verified content."""

from dataclasses import dataclass
from enum import Enum


class Difficulty(Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class ContentType(Enum):
    DEFINITION = "definition"
    EXPLANATION = "explanation"
    ANALOGY = "analogy"
    WORKED_EXAMPLE = "worked_example"
    FORMULA = "formula"
    CODE = "code"
    VISUAL = "visual"
    MISCONCEPTION = "misconception"
    ASSESSMENT = "assessment"
    PRACTICE = "practice"
    NOTE = "note"


@dataclass(frozen=True)
class SpeechSegment:
    """A single interruptible teaching segment with timing metadata."""

    type: ContentType
    content: str
    language: str = "hinglish"
    difficulty: Difficulty = Difficulty.BEGINNER
    duration_estimate_sec: float = 5.0
    pause_after_ms: int = 500
    speed_wpm: int = 130
    interruptible: bool = True
    visual_cue: str | None = None
    math_expressions: tuple[str, ...] = ()


@dataclass(frozen=True)
class Subtopic:
    """A granular learning unit within a topic."""

    id: str
    title: str
    definition: str
    teaching_segments: tuple[SpeechSegment, ...]
    formulas: tuple[str, ...] = ()
    code_examples: tuple[str, ...] = ()
    visual_specs: tuple[str, ...] = ()
    misconceptions: tuple[str, ...] = ()
    assessment_questions: tuple[dict, ...] = ()
    practice_exercises: tuple[dict, ...] = ()
    prerequisites: tuple[str, ...] = ()
    difficulty: Difficulty = Difficulty.BEGINNER
    verified: bool = True
    illustrative_only: tuple[str, ...] = ()


@dataclass(frozen=True)
class Topic:
    """A topic containing multiple subtopics."""

    id: str
    title: str
    summary: str
    subtopics: tuple[Subtopic, ...]
    flow: tuple[str, ...] = ()
    difficulty: Difficulty = Difficulty.BEGINNER


@dataclass(frozen=True)
class Module:
    """A module containing multiple topics."""

    id: str
    title: str
    summary: str
    topics: tuple[Topic, ...]
    prerequisites: tuple[str, ...] = ()
    difficulty: Difficulty = Difficulty.BEGINNER


@dataclass(frozen=True)
class Subject:
    """Complete subject with modules, topics, and subtopics."""

    id: str
    title: str
    description: str
    modules: tuple[Module, ...]
    language_support: tuple[str, ...] = ("english", "hindi", "hinglish")


def create_ml_subject() -> Subject:
    """Create the complete Machine Learning subject knowledge base."""

    # Module 1: Introduction to Machine Learning
    module1 = _create_module_1_introduction()

    # Module 2: Types of Machine Learning
    module2 = _create_module_2_types()

    # Module 3: Data Preprocessing
    module3 = _create_module_3_preprocessing()

    # Module 4: Mathematics for ML
    module4 = _create_module_4_mathematics()

    # Module 5: Linear Regression
    module5 = _create_module_5_linear_regression()

    # Additional modules (6-20) - abbreviated for now
    modules = (module1, module2, module3, module4, module5)

    return Subject(
        id="machine-learning",
        title="Machine Learning",
        description="Complete ML curriculum from fundamentals to end-to-end projects",
        modules=modules,
    )


def _create_module_1_introduction() -> Module:
    """Create Module 1: Introduction to Machine Learning."""

    # Subtopic 1.1: What is Machine Learning?
    subtopic_1_1 = Subtopic(
        id="1.1",
        title="What is Machine Learning?",
        definition=(
            "Machine Learning is a branch of Artificial Intelligence that enables "
            "computer systems to learn patterns from data and improve their performance "
            "on tasks without being explicitly programmed for every possible situation."
        ),
        teaching_segments=(
            SpeechSegment(
                type=ContentType.ANALOGY,
                content=(
                    "Okay, aaj hum Machine Learning bilkul basics se samjhenge. "
                    "Sabse pehle ek simple example lete hain. Imagine karo ki tum ek "
                    "computer ko cats aur dogs identify karna sikhana chahte ho."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
                pause_after_ms=800,
                speed_wpm=125,
                visual_cue="cat_dog_photos",
            ),
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Traditional programming mein tumhe manually rules likhne padenge. "
                    "Lekin problem ye hai ki har cat aur dog same nahi dikhta. "
                    "Machine Learning mein hum computer ko cats aur dogs ki bahut saari "
                    "labelled images dete hain. Model un images se patterns learn karta hai."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
                pause_after_ms=600,
                speed_wpm=120,
            ),
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Training ke baad jab hum usko ek new image dete hain, toh model "
                    "learned patterns ke basis par prediction karta hai. Isi process ko "
                    "hum Machine Learning kehte hain."
                ),
                language="hinglish",
                duration_estimate_sec=7.0,
                pause_after_ms=500,
                speed_wpm=130,
            ),
            SpeechSegment(
                type=ContentType.MISCONCEPTION,
                content=(
                    "Ab ek important cheez samjho. Machine Learning ka matlab ye nahi hai "
                    "ki computer insaan ki tarah sochne laga. Woh mathematical patterns "
                    "learn kar raha hai."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
                pause_after_ms=800,
                speed_wpm=110,
            ),
            SpeechSegment(
                type=ContentType.ASSESSMENT,
                content="Chalo ek quick question. Machine Learning mein model patterns kahan se learn karta hai?",
                language="hinglish",
                duration_estimate_sec=4.0,
                pause_after_ms=2000,
                speed_wpm=120,
                interruptible=True,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("cat_dog_classification_flow", "traditional_vs_ml_table"),
        misconceptions=(
            "ML models think like humans",
            "ML always produces correct answers",
            "ML doesn't need data",
        ),
        assessment_questions=(
            {
                "question": "Where does an ML model learn patterns from?",
                "expected_answer": "Training data (labelled examples)",
                "type": "conceptual",
                "difficulty": "beginner",
            },
            {
                "question": "What is the key difference between traditional programming and ML?",
                "expected_answer": "Traditional: rules written manually. ML: patterns learned from data.",
                "type": "comparison",
                "difficulty": "beginner",
            },
        ),
        practice_exercises=(
            {
                "type": "identify",
                "prompt": "Identify whether this is traditional programming or ML: A spam filter that learns from marked emails.",
                "answer": "Machine Learning",
            },
        ),
        difficulty=Difficulty.BEGINNER,
        verified=True,
        illustrative_only=("cat and dog recognition example",),
    )

    # Subtopic 1.2: Traditional Programming vs Machine Learning
    subtopic_1_2 = Subtopic(
        id="1.2",
        title="Traditional Programming vs Machine Learning",
        definition=(
            "Traditional programming applies manually written rules to inputs. "
            "Machine Learning learns patterns from labelled examples to make predictions."
        ),
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Traditional programming mein developer computer ko rules deta hai. "
                    "Supervised Machine Learning mein developer training examples aur "
                    "correct answers provide karta hai. Algorithm un examples se mathematical "
                    "relationships learn karta hai. Isi wajah se trained model new data "
                    "par predictions kar sakta hai."
                ),
                language="hinglish",
                duration_estimate_sec=12.0,
                pause_after_ms=600,
                speed_wpm=120,
                visual_cue="traditional_vs_ml_table",
            ),
            SpeechSegment(
                type=ContentType.WORKED_EXAMPLE,
                content=(
                    "Calculator traditional programming ka example hai - hum addition ka "
                    "rule likhte hain. Spam detection ML ka example hai - hum spam aur "
                    "legitimate emails ke examples dete hain, model khud patterns dhoondta hai."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
                pause_after_ms=500,
                speed_wpm=125,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("traditional_vs_ml_comparison_table",),
        misconceptions=(
            "ML doesn't use code",
            "Traditional programming can't handle complex tasks",
        ),
        assessment_questions=(
            {
                "question": "Which approach learns from labelled examples?",
                "expected_answer": "Machine Learning",
                "type": "conceptual",
            },
            {
                "question": "Give an example of traditional programming.",
                "expected_answer": "Calculator, tax calculation software",
                "type": "application",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    # Subtopic 1.3: Important Terminology
    subtopic_1_3 = Subtopic(
        id="1.3",
        title="Important Terminology",
        definition="Core vocabulary for Machine Learning: dataset, feature, label, algorithm, model, training, testing, prediction, inference.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.DEFINITION,
                content=(
                    "Chalo ab important terms samjhte hain. Dataset matlab collection of data. "
                    "Feature matlab input information jo model use karta hai. Label matlab "
                    "supervised learning mein correct target value. Algorithm matlab method "
                    "jo patterns learn karta hai. Model matlab learned mathematical representation."
                ),
                language="hinglish",
                duration_estimate_sec=12.0,
                pause_after_ms=600,
                speed_wpm=115,
                visual_cue="terminology_table",
            ),
            SpeechSegment(
                type=ContentType.DEFINITION,
                content=(
                    "Training matlab data se learn karne ka process. Testing matlab unseen data "
                    "par performance evaluate karna. Prediction matlab trained model ka output. "
                    "Inference matlab trained model use karke outputs generate karna."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
                pause_after_ms=500,
                speed_wpm=120,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("ml_terminology_table",),
        misconceptions=(
            "Feature and label are the same",
            "Training and testing use the same data",
        ),
        assessment_questions=(
            {
                "question": "What is a feature in ML?",
                "expected_answer": "Input information used by the model",
                "type": "definition",
            },
            {
                "question": "What is the difference between training and testing?",
                "expected_answer": "Training learns from data; testing evaluates on unseen data",
                "type": "comparison",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    # Subtopic 1.4: Practical Example - Student Marks Prediction
    subtopic_1_4 = Subtopic(
        id="1.4",
        title="Practical Example: Student Marks Prediction",
        definition="Linear relationship between study hours and marks: y = 10x + 20",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.WORKED_EXAMPLE,
                content=(
                    "Ab ek practical example lete hain. Suppose we have training data: "
                    "1 hour study -> 30 marks, 2 hours -> 40 marks, 3 hours -> 50 marks, "
                    "4 hours -> 60 marks, 5 hours -> 70 marks."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
                pause_after_ms=600,
                speed_wpm=125,
                visual_cue="study_marks_table",
            ),
            SpeechSegment(
                type=ContentType.FORMULA,
                content=(
                    "Model learn karta hai relationship: y = 10x + 20. Yahan x hai study hours "
                    "aur y hai predicted marks. Har ek hour ke liye 10 marks badhte hain. "
                    "Starting point 20 marks hai."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
                pause_after_ms=500,
                speed_wpm=115,
                math_expressions=("y = 10x + 20", "y = 10(6) + 20 = 80"),
                visual_cue="linear_plot",
            ),
            SpeechSegment(
                type=ContentType.WORKED_EXAMPLE,
                content=(
                    "Ab 6 hours ke liye predict karte hain: y = 10 times 6 plus 20 = 80 marks. "
                    "Ye extrapolation hai kyunki 6 hours training range (1-5) ke bahar hai. "
                    "Ye sirf illustrative data hai, real grades predict nahi karta."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
                pause_after_ms=800,
                speed_wpm=120,
                math_expressions=("y = 10(6) + 20 = 80",),
            ),
        ),
        formulas=("y = 10x + 20", "y = 10(6) + 20 = 80"),
        code_examples=(),
        visual_specs=("study_marks_scatter_plot", "linear_regression_line", "prediction_marker"),
        misconceptions=(
            "The line predicts actual exam results",
            "Extrapolation is always reliable",
            "Zero training error means perfect model",
        ),
        assessment_questions=(
            {
                "question": "What does the model predict for 6 hours of study?",
                "expected_answer": "80 marks",
                "type": "calculation",
            },
            {
                "question": "Why is this called extrapolation?",
                "expected_answer": "6 hours is outside the training range of 1-5 hours",
                "type": "conceptual",
            },
            {
                "question": "Does zero training error mean the model will work well on new data?",
                "expected_answer": "No, test error remains unknown",
                "type": "conceptual",
            },
        ),
        practice_exercises=(
            {
                "type": "calculate",
                "prompt": "Predict marks for 3.5 hours of study",
                "answer": "55 marks",
            },
        ),
        difficulty=Difficulty.BEGINNER,
        verified=True,
        illustrative_only=("student marks dataset", "linear relationship assumption"),
    )

    # Subtopic 1.5: First ML Python Program
    subtopic_1_5 = Subtopic(
        id="1.5",
        title="First Machine Learning Python Program",
        definition="Using scikit-learn LinearRegression to fit and predict.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.CODE,
                content=(
                    "Ab apna pehla ML code likhte hain. from sklearn.linear_model import "
                    "LinearRegression. Training data: X = [[1], [2], [3], [4], [5]] aur "
                    "y = [30, 40, 50, 60, 70]. Model create karte hain: model = LinearRegression(). "
                    "Training: model.fit(X, y). Prediction: model.predict([[6]]). Output: [80.]"
                ),
                language="hinglish",
                duration_estimate_sec=15.0,
                pause_after_ms=800,
                speed_wpm=110,
                visual_cue="code_walkthrough",
            ),
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Important: fit() method coefficients learn karta hai training data se. "
                    "predict() method un coefficients ko use karta hai naye inputs par. "
                    "fit() ke baad model.coef_ approximately 10 hoga aur model.intercept_ "
                    "approximately 20. Yeh verify karta hai ki model sahi seekha."
                ),
                language="hinglish",
                duration_estimate_sec=12.0,
                pause_after_ms=600,
                speed_wpm=115,
            ),
        ),
        formulas=(),
        code_examples=(
            "from sklearn.linear_model import LinearRegression\n"
            "X = [[1], [2], [3], [4], [5]]\n"
            "y = [30, 40, 50, 60, 70]\n"
            "model = LinearRegression()\n"
            "model.fit(X, y)\n"
            "prediction = model.predict([[6]])\n"
            "print(prediction)  # [80.]",
        ),
        visual_specs=("code_annotation_fit_predict", "coefficient_inspection"),
        misconceptions=(
            "Creating the model object trains it",
            "predict() retrains the model",
            "fit() and predict() do the same thing",
        ),
        assessment_questions=(
            {
                "question": "Which method learns the coefficients from training data?",
                "expected_answer": "fit()",
                "type": "conceptual",
            },
            {
                "question": "Which method uses the fitted model on new data?",
                "expected_answer": "predict()",
                "type": "conceptual",
            },
            {
                "question": "What should model.coef_ and model.intercept_ be approximately?",
                "expected_answer": "coef_ ≈ 10, intercept_ ≈ 20",
                "type": "verification",
            },
        ),
        practice_exercises=(
            {
                "type": "code",
                "prompt": "Modify the code to predict for 7 hours",
                "answer": "model.predict([[7]])",
            },
        ),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    topic_1 = Topic(
        id="introduction-to-ml",
        title="Introduction to Machine Learning",
        summary="What ML is, how it differs from traditional programming, key terminology, and a first practical example with code.",
        subtopics=(subtopic_1_1, subtopic_1_2, subtopic_1_3, subtopic_1_4, subtopic_1_5),
        flow=("What is ML? → Traditional vs ML → Terminology → Practical Example → First Python Program",),
        difficulty=Difficulty.BEGINNER,
    )

    return Module(
        id="1",
        title="Introduction to Machine Learning",
        summary="Foundation concepts: what ML is, how it differs from traditional programming, key terms, and a hands-on example.",
        topics=(topic_1,),
        difficulty=Difficulty.BEGINNER,
    )


def _create_module_2_types() -> Module:
    """Create Module 2: Types of Machine Learning."""

    subtopic_2_1 = Subtopic(
        id="2.1",
        title="Supervised Learning",
        definition="Learning from labelled examples where each input has a known target output.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Supervised learning mein har training example ke saath uska correct answer "
                    "hota hai - ise label kehte hain. Jaise spam emails marked 'spam' aur "
                    "normal emails marked 'not spam'. Model in examples se learn karta hai."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Do main types hain: Classification - category predict karna jaise "
                    "spam ya not spam. Regression - number predict karna jaise house price "
                    "ya student marks."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("supervised_learning_diagram", "classification_vs_regression"),
        misconceptions=("Supervised learning doesn't need labels",),
        assessment_questions=(
            {
                "question": "What is the key characteristic of supervised learning?",
                "expected_answer": "Labelled training examples",
                "type": "definition",
            },
            {
                "question": "Difference between classification and regression?",
                "expected_answer": "Classification predicts categories, regression predicts numbers",
                "type": "comparison",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_2_2 = Subtopic(
        id="2.2",
        title="Unsupervised Learning",
        definition="Finding structure in data without target labels.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Unsupervised learning mein koi labels nahi hote. Sirf data hota hai. "
                    "Algorithm khud patterns dhoondta hai. Jaise customer segmentation - "
                    "humne nahi bataya kaun sa group hai, algorithm khud groups bana deta hai."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Main types: Clustering - similar items group karna. Dimensionality reduction - "
                    "features kam karna bina important information khoye. Anomaly detection - "
                    "unusual patterns dhoondna."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("clustering_visualization", "pca_visualization"),
        misconceptions=("Unsupervised learning has no evaluation",),
        assessment_questions=(
            {
                "question": "What is clustering?",
                "expected_answer": "Grouping similar items together without predefined labels",
                "type": "definition",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_2_3 = Subtopic(
        id="2.3",
        title="Reinforcement Learning",
        definition="Learning through trial and error with rewards and penalties.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Reinforcement learning mein agent environment mein actions leta hai. "
                    "Sahi action par reward milta hai, galat par penalty. Jaise game khelna - "
                    "jeetne par points, haarne par negative points. Agent maximize karta hai total reward."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("rl_agent_environment_loop"),
        misconceptions=("RL is same as supervised learning",),
        assessment_questions=(
            {
                "question": "What does the agent maximize in RL?",
                "expected_answer": "Cumulative reward",
                "type": "definition",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.INTERMEDIATE,
        verified=True,
    )

    topic_2 = Topic(
        id="types-of-ml",
        title="Types of Machine Learning",
        summary="Supervised, unsupervised, and reinforcement learning with examples.",
        subtopics=(subtopic_2_1, subtopic_2_2, subtopic_2_3),
        flow=("Supervised → Unsupervised → Reinforcement"),
        difficulty=Difficulty.BEGINNER,
    )

    return Module(
        id="2",
        title="Types of Machine Learning",
        summary="Three main paradigms: supervised (labelled data), unsupervised (no labels), reinforcement (rewards).",
        topics=(topic_2,),
        prerequisites=("1",),
        difficulty=Difficulty.BEGINNER,
    )


def _create_module_3_preprocessing() -> Module:
    """Create Module 3: Data Preprocessing."""

    subtopic_3_1 = Subtopic(
        id="3.1",
        title="Data Cleaning",
        definition="Handling missing values, duplicates, and outliers.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Data cleaning sabse pehla step hai. Missing values handle karne ke liye "
                    "hum mean, median ya mode se fill kar sakte hain, ya rows drop kar sakte hain. "
                    "Duplicates remove karte hain. Outliers detect karke decide karte hain keep "
                    "karna hai ya remove."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=(),
        code_examples=(),
        visual_specs=("missing_values_strategies", "outlier_detection_boxplot"),
        misconceptions=("Always drop rows with missing values",),
        assessment_questions=(
            {
                "question": "How to handle missing values?",
                "expected_answer": "Impute with mean/median/mode or drop rows",
                "type": "application",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_3_2 = Subtopic(
        id="3.2",
        title="Feature Scaling",
        definition="Normalizing features to similar ranges for algorithms sensitive to scale.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Feature scaling bahut important hai algorithms jaise KNN, SVM, Neural Networks "
                    "ke liye. Standardization (z-score) mean 0 aur std 1 karta hai. Normalization "
                    "(min-max) 0 to 1 range mein laata hai. Fit sirf training data par, apply "
                    "test data par."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("z = (x - μ) / σ", "x_norm = (x - x_min) / (x_max - x_min)"),
        code_examples=(),
        visual_specs=("scaling_comparison"),
        misconceptions=("Scale test data independently", "All algorithms need scaling"),
        assessment_questions=(
            {
                "question": "Why fit scaler only on training data?",
                "expected_answer": "Prevents data leakage from test set",
                "type": "conceptual",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_3_3 = Subtopic(
        id="3.3",
        title="Train-Test Split",
        definition="Separating data into training and evaluation sets.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Train-test split model evaluation ke liye zaroori hai. Typical split 80-20 "
                    "ya 70-30. Random state fix karte hain reproducibility ke liye. Stratified "
                    "split use karte hain classification mein class balance maintain karne ke liye."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
        ),
        formulas=(),
        code_examples=(
            "from sklearn.model_selection import train_test_split\n"
            "X_train, X_test, y_train, y_test = train_test_split(\n"
            "    X, y, test_size=0.2, random_state=42, stratify=y\n"
            ")",
        ),
        visual_specs=("train_test_split_diagram"),
        misconceptions=("Test data can be used for tuning",),
        assessment_questions=(
            {
                "question": "What is data leakage?",
                "expected_answer": "Using test information during training",
                "type": "conceptual",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    topic_3 = Topic(
        id="data-preprocessing",
        title="Data Preprocessing",
        summary="Cleaning, scaling, and splitting data for ML.",
        subtopics=(subtopic_3_1, subtopic_3_2, subtopic_3_3),
        flow=("Clean → Scale → Split"),
        difficulty=Difficulty.BEGINNER,
    )

    return Module(
        id="3",
        title="Data Preprocessing",
        summary="Prepare raw data: handle missing values, scale features, split train/test.",
        topics=(topic_3,),
        prerequisites=("1", "2"),
        difficulty=Difficulty.BEGINNER,
    )


def _create_module_4_mathematics() -> Module:
    """Create Module 4: Mathematics for ML."""

    subtopic_4_1 = Subtopic(
        id="4.1",
        title="Linear Algebra Basics",
        definition="Vectors, matrices, and operations for ML.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Linear algebra ML ka foundation hai. Vectors features represent karte hain. "
                    "Matrices datasets represent karte hain. Dot product similarity measure karta hai. "
                    "Matrix multiplication transformations apply karta hai."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
        ),
        formulas=("a · b = Σ aᵢbᵢ", "(AB)ᵢⱼ = Σ AᵢₖBₖⱼ"),
        code_examples=(),
        visual_specs=("vector_visualization", "matrix_multiplication"),
        misconceptions=(),
        assessment_questions=(
            {
                "question": "What does a vector represent in ML?",
                "expected_answer": "Features of one example",
                "type": "definition",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_4_2 = Subtopic(
        id="4.2",
        title="Probability and Statistics",
        definition="Uncertainty, distributions, and statistical measures.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Probability uncertainty quantify karta hai. Random variables, distributions "
                    "(Gaussian, Bernoulli), expectation, variance. Bayes' theorem posterior "
                    "probability calculate karta hai. Statistics se data summarize karte hain."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("P(A|B) = P(B|A)P(A)/P(B)", "μ = E[X]", "σ² = E[(X-μ)²]"),
        code_examples=(),
        visual_specs=("gaussian_distribution", "bayes_theorem_diagram"),
        misconceptions=(),
        assessment_questions=(),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_4_3 = Subtopic(
        id="4.3",
        title="Calculus for Optimization",
        definition="Derivatives, gradients, and gradient descent.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Calculus optimization ke liye use hota hai. Derivative slope batata hai. "
                    "Gradient vector of partial derivatives. Gradient descent steps opposite "
                    "gradient direction mein leta hai loss minimize karne ke liye. Learning rate "
                    "step size control karta hai."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("df/dx = lim(h→0) (f(x+h)-f(x))/h", "θ ← θ - α∇L(θ)"),
        code_examples=(),
        visual_specs=("gradient_descent_visualization", "learning_rate_effect"),
        misconceptions=("Larger learning rate always converges faster",),
        assessment_questions=(
            {
                "question": "What does the learning rate control?",
                "expected_answer": "Step size in gradient descent",
                "type": "conceptual",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.INTERMEDIATE,
        verified=True,
    )

    topic_4 = Topic(
        id="mathematics-for-ml",
        title="Mathematics for ML",
        summary="Linear algebra, probability, and calculus foundations.",
        subtopics=(subtopic_4_1, subtopic_4_2, subtopic_4_3),
        flow=("Linear Algebra → Probability → Calculus"),
        difficulty=Difficulty.BEGINNER,
    )

    return Module(
        id="4",
        title="Mathematics for ML",
        summary="Essential math: vectors/matrices, probability/distributions, derivatives/gradients.",
        topics=(topic_4,),
        prerequisites=("1",),
        difficulty=Difficulty.BEGINNER,
    )


def _create_module_5_linear_regression() -> Module:
    """Create Module 5: Linear Regression."""

    subtopic_5_1 = Subtopic(
        id="5.1",
        title="Simple Linear Regression",
        definition="Predicting a numerical target with one feature using a straight line.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Simple linear regression ek feature se target predict karta hai. Equation: "
                    "y = wx + b. Wahi student marks example: y = 10x + 20. Slope (w) batata hai "
                    "har unit x ke liye y kitna badhta hai. Intercept (b) x=0 par y ka value hai."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("y = wx + b", "ŷ = wx + b"),
        code_examples=(),
        visual_specs=("simple_linear_regression_plot"),
        misconceptions=("Line always fits perfectly",),
        assessment_questions=(
            {
                "question": "What does the slope represent?",
                "expected_answer": "Change in y per unit change in x",
                "type": "definition",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_5_2 = Subtopic(
        id="5.2",
        title="Cost Function (MSE)",
        definition="Mean Squared Error measures prediction error.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Cost function batata hai model kitna galat predict kar raha hai. MSE: "
                    "average of squared differences between actual aur predicted. Squared isliye "
                    "ki positive/negative errors cancel na hon. Minimize karte hain MSE ko."
                ),
                language="hinglish",
                duration_estimate_sec=8.0,
            ),
        ),
        formulas=("MSE = (1/n) Σ (yᵢ - ŷᵢ)²"),
        code_examples=(),
        visual_specs=("mse_visualization", "loss_landscape"),
        misconceptions=("Lower training MSE always better",),
        assessment_questions=(
            {
                "question": "Why square the errors in MSE?",
                "expected_answer": "Prevents positive/negative cancellation, penalizes large errors",
                "type": "conceptual",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    subtopic_5_3 = Subtopic(
        id="5.3",
        title="Gradient Descent for Linear Regression",
        definition="Iteratively updating parameters to minimize MSE.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Gradient descent parameters update karta hai: w ← w - α(∂MSE/∂w), "
                    "b ← b - α(∂MSE/∂b). Partial derivatives batate hain kaunse direction mein "
                    "MSE kam hoga. Learning rate α step size control karta hai. Converge hone "
                    "tak repeat karte hain."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("∂MSE/∂w = -(2/n) Σ xᵢ(yᵢ - ŷᵢ)", "∂MSE/∂b = -(2/n) Σ (yᵢ - ŷᵢ)"),
        code_examples=(),
        visual_specs=("gradient_descent_steps", "learning_rate_comparison"),
        misconceptions=("Gradient descent always finds global minimum",),
        assessment_questions=(
            {
                "question": "What happens if learning rate is too large?",
                "expected_answer": "Overshoots minimum, may diverge",
                "type": "conceptual",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.INTERMEDIATE,
        verified=True,
    )

    subtopic_5_4 = Subtopic(
        id="5.4",
        title="Multiple Linear Regression",
        definition="Multiple features predicting a numerical target.",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Multiple linear regression: y = w₁x₁ + w₂x₂ + ... + wₙxₙ + b. "
                    "Har feature ka apna weight hota hai. Matrix form: ŷ = Xw + b. "
                    "Normal equation: w = (XᵀX)⁻¹Xᵀy (closed form). Ya gradient descent use karo."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("ŷ = Xw + b", "w = (XᵀX)⁻¹Xᵀy"),
        code_examples=(),
        visual_specs=("multiple_regression_3d"),
        misconceptions=("More features always better",),
        assessment_questions=(),
        practice_exercises=(),
        difficulty=Difficulty.INTERMEDIATE,
        verified=True,
    )

    subtopic_5_5 = Subtopic(
        id="5.5",
        title="Model Evaluation for Regression",
        definition="Metrics: MAE, MSE, RMSE, R².",
        teaching_segments=(
            SpeechSegment(
                type=ContentType.EXPLANATION,
                content=(
                    "Regression evaluation: MAE - mean absolute error, MSE - mean squared error, "
                    "RMSE - root MSE (same units as target), R² - coefficient of determination "
                    "(variance explained). R² = 1 perfect fit, 0 baseline, negative worse than baseline."
                ),
                language="hinglish",
                duration_estimate_sec=10.0,
            ),
        ),
        formulas=("MAE = (1/n) Σ |yᵢ - ŷᵢ|", "R² = 1 - SS_res/SS_tot"),
        code_examples=(),
        visual_specs=("regression_metrics_comparison"),
        misconceptions=("High R² always means good model",),
        assessment_questions=(
            {
                "question": "What does R² = 0.8 mean?",
                "expected_answer": "Model explains 80% of variance in target",
                "type": "interpretation",
            },
        ),
        practice_exercises=(),
        difficulty=Difficulty.BEGINNER,
        verified=True,
    )

    topic_5 = Topic(
        id="linear-regression",
        title="Linear Regression",
        summary="Simple and multiple linear regression, cost functions, gradient descent, and evaluation.",
        subtopics=(subtopic_5_1, subtopic_5_2, subtopic_5_3, subtopic_5_4, subtopic_5_5),
        flow=("Simple LR → Cost Function → Gradient Descent → Multiple LR → Evaluation"),
        difficulty=Difficulty.BEGINNER,
    )

    return Module(
        id="5",
        title="Linear Regression",
        summary="Predicting numerical targets: simple/multiple regression, MSE, gradient descent, evaluation metrics.",
        topics=(topic_5,),
        prerequisites=("1", "3", "4"),
        difficulty=Difficulty.BEGINNER,
    )


# Global instance
ML_SUBJECT = create_ml_subject()


def get_subject(subject_id: str) -> Subject | None:
    """Get subject by ID."""
    if subject_id == "machine-learning":
        return ML_SUBJECT
    return None


def get_module(subject: Subject, module_id: str) -> Module | None:
    """Get module by ID from subject."""
    for module in subject.modules:
        if module.id == module_id:
            return module
    return None


def get_topic(module: Module, topic_id: str) -> Topic | None:
    """Get topic by ID from module."""
    for topic in module.topics:
        if topic.id == topic_id:
            return topic
    return None


def get_subtopic(topic: Topic, subtopic_id: str) -> Subtopic | None:
    """Get subtopic by ID from topic."""
    for subtopic in topic.subtopics:
        if subtopic.id == subtopic_id:
            return subtopic
    return None
