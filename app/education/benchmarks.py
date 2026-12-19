"""Quality Evaluation Benchmarks - Test datasets for evaluating teaching quality."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class BenchmarkCategory(Enum):
    TECHNICAL_KNOWLEDGE = "technical_knowledge"
    HINGLISH_PRONUNCIATION = "hinglish_pronunciation"
    ANSWER_EVALUATION = "answer_evaluation"
    MATH_EXPLANATION = "math_explanation"
    INTERRUPTION_RESUMPTION = "interruption_resumption"
    VISUAL_ACCURACY = "visual_accuracy"
    MISCONCEPTION_CORRECTION = "misconception_correction"


@dataclass
class BenchmarkCase:
    """A single benchmark test case."""
    id: str
    category: BenchmarkCategory
    input_data: dict
    expected_output: dict
    evaluation_criteria: dict
    difficulty: str = "medium"
    tags: list[str] = field(default_factory=list)


def create_technical_knowledge_benchmarks() -> list[BenchmarkCase]:
    """50 technical knowledge questions."""
    cases = []
    
    # Module 1: Introduction to ML (10 questions)
    ml_intro_questions = [
        ("tk_1_1", "What is Machine Learning?", 
         "A branch of AI that enables systems to learn patterns from data without explicit programming for every situation."),
        ("tk_1_2", "Where does an ML model learn patterns from?",
         "Training data (labelled examples)"),
        ("tk_1_3", "What is the key difference between traditional programming and ML?",
         "Traditional: rules written manually. ML: patterns learned from data."),
        ("tk_1_4", "What is a feature in ML?",
         "Input information used by the model"),
        ("tk_1_5", "What is a label in supervised learning?",
         "The correct target value for a training example"),
        ("tk_1_6", "What is the difference between training and testing?",
         "Training learns from data; testing evaluates on unseen data"),
        ("tk_1_7", "In the student marks example, what is the feature?",
         "Study hours"),
        ("tk_1_8", "In the student marks example, what is the label?",
         "Marks"),
        ("tk_1_9", "What does the model predict for 6 hours of study?",
         "80 marks"),
        ("tk_1_10", "Why is predicting for 6 hours called extrapolation?",
         "6 hours is outside the training range of 1-5 hours"),
    ]
    
    for qid, question, expected in ml_intro_questions:
        cases.append(BenchmarkCase(
            id=qid,
            category=BenchmarkCategory.TECHNICAL_KNOWLEDGE,
            input_data={"question": question, "subtopic": "1.1"},
            expected_output={"answer": expected},
            evaluation_criteria={"type": "semantic_match", "threshold": 0.7},
            difficulty="beginner",
            tags=["ml_intro", "module_1"],
        ))
    
    # Module 2: Types of ML (10 questions)
    ml_types_questions = [
        ("tk_2_1", "What is supervised learning?",
         "Learning from labelled examples where each input has a known target output"),
        ("tk_2_2", "What is classification?",
         "Predicting a category such as spam or not spam"),
        ("tk_2_3", "What is regression?",
         "Estimating a numerical target such as house price"),
        ("tk_2_4", "What is unsupervised learning?",
         "Finding structure in data without target labels"),
        ("tk_2_5", "What is clustering?",
         "Grouping similar items together without predefined labels"),
        ("tk_2_6", "What is reinforcement learning?",
         "Learning through trial and error with rewards and penalties"),
        ("tk_2_7", "What does the agent maximize in RL?",
         "Cumulative reward"),
        ("tk_2_8", "Give an example of supervised learning.",
         "Spam detection, image classification, price prediction"),
        ("tk_2_9", "Give an example of unsupervised learning.",
         "Customer segmentation, anomaly detection"),
        ("tk_2_10", "When would you use unsupervised learning?",
         "When you have data but no labels"),
    ]
    
    for qid, question, expected in ml_types_questions:
        cases.append(BenchmarkCase(
            id=qid,
            category=BenchmarkCategory.TECHNICAL_KNOWLEDGE,
            input_data={"question": question, "subtopic": "2.1"},
            expected_output={"answer": expected},
            evaluation_criteria={"type": "semantic_match", "threshold": 0.7},
            difficulty="beginner",
            tags=["ml_types", "module_2"],
        ))
    
    # Module 3: Data Preprocessing (10 questions)
    preprocessing_questions = [
        ("tk_3_1", "How do you handle missing values?",
         "Impute with mean/median/mode or drop rows"),
        ("tk_3_2", "Why fit scaler only on training data?",
         "Prevents data leakage from test set"),
        ("tk_3_3", "What is data leakage?",
         "Using test information during training"),
        ("tk_3_4", "What is standardization?",
         "Transform features to zero mean and unit variance"),
        ("tk_3_5", "What is normalization?",
         "Scale features to 0-1 range"),
        ("tk_3_6", "Which algorithms need feature scaling?",
         "KNN, SVM, Neural Networks, Gradient Descent based"),
        ("tk_3_7", "What is stratified split?",
         "Maintains class balance in train/test splits"),
        ("tk_3_8", "Why use random state in train_test_split?",
         "Reproducibility"),
        ("tk_3_9", "Typical train-test split ratio?",
         "80-20 or 70-30"),
        ("tk_3_10", "What are outliers?",
         "Data points significantly different from others"),
    ]
    
    for qid, question, expected in preprocessing_questions:
        cases.append(BenchmarkCase(
            id=qid,
            category=BenchmarkCategory.TECHNICAL_KNOWLEDGE,
            input_data={"question": question, "subtopic": "3.1"},
            expected_output={"answer": expected},
            evaluation_criteria={"type": "semantic_match", "threshold": 0.7},
            difficulty="beginner",
            tags=["preprocessing", "module_3"],
        ))
    
    # Module 4: Mathematics (10 questions)
    math_questions = [
        ("tk_4_1", "What does a vector represent in ML?",
         "Features of one example"),
        ("tk_4_2", "What is dot product used for?",
         "Measuring similarity between vectors"),
        ("tk_4_3", "What is Bayes' theorem?",
         "P(A|B) = P(B|A)P(A)/P(B)"),
        ("tk_4_4", "What is expectation?",
         "Average value of a random variable"),
        ("tk_4_5", "What is variance?",
         "Measure of spread around the mean"),
        ("tk_4_6", "What does derivative represent?",
         "Rate of change / slope"),
        ("tk_4_7", "What is gradient?",
         "Vector of partial derivatives"),
        ("tk_4_8", "What does gradient descent do?",
         "Steps opposite gradient to minimize loss"),
        ("tk_4_9", "What does learning rate control?",
         "Step size in gradient descent"),
        ("tk_4_10", "What happens if learning rate is too large?",
         "Overshoots minimum, may diverge"),
    ]
    
    for qid, question, expected in math_questions:
        cases.append(BenchmarkCase(
            id=qid,
            category=BenchmarkCategory.TECHNICAL_KNOWLEDGE,
            input_data={"question": question, "subtopic": "4.1"},
            expected_output={"answer": expected},
            evaluation_criteria={"type": "semantic_match", "threshold": 0.7},
            difficulty="intermediate",
            tags=["mathematics", "module_4"],
        ))
    
    # Module 5: Linear Regression (10 questions)
    lr_questions = [
        ("tk_5_1", "What is the equation for simple linear regression?",
         "y = wx + b"),
        ("tk_5_2", "What does the slope represent?",
         "Change in y per unit change in x"),
        ("tk_5_3", "What does the intercept represent?",
         "Value of y when x = 0"),
        ("tk_5_4", "What is MSE?",
         "Mean Squared Error - average of squared prediction errors"),
        ("tk_5_5", "Why square the errors in MSE?",
         "Prevents positive/negative cancellation, penalizes large errors"),
        ("tk_5_6", "What is the gradient descent update rule?",
         "w ← w - α(∂MSE/∂w)"),
        ("tk_5_7", "What is multiple linear regression?",
         "y = w₁x₁ + w₂x₂ + ... + wₙxₙ + b"),
        ("tk_5_8", "What is R²?",
         "Coefficient of determination - variance explained"),
        ("tk_5_9", "What does R² = 0.8 mean?",
         "Model explains 80% of variance in target"),
        ("tk_5_10", "What is MAE?",
         "Mean Absolute Error - average absolute prediction error"),
    ]
    
    for qid, question, expected in lr_questions:
        cases.append(BenchmarkCase(
            id=qid,
            category=BenchmarkCategory.TECHNICAL_KNOWLEDGE,
            input_data={"question": question, "subtopic": "5.1"},
            expected_output={"answer": expected},
            evaluation_criteria={"type": "semantic_match", "threshold": 0.7},
            difficulty="intermediate",
            tags=["linear_regression", "module_5"],
        ))
    
    return cases


def create_hinglish_pronunciation_benchmarks() -> list[BenchmarkCase]:
    """30 Hinglish pronunciation cases."""
    cases = []
    
    pronunciations = [
        ("hp_1", "Machine Learning", "machine learning", "Technical term in English"),
        ("hp_2", "Supervised Learning", "supervised learning", "Technical term in English"),
        ("hp_3", "Unsupervised Learning", "unsupervised learning", "Technical term in English"),
        ("hp_4", "Reinforcement Learning", "reinforcement learning", "Technical term in English"),
        ("hp_5", "Linear Regression", "linear regression", "Technical term in English"),
        ("hp_6", "Gradient Descent", "gradient descent", "Technical term in English"),
        ("hp_7", "Overfitting", "overfitting", "Technical term in English"),
        ("hp_8", "Underfitting", "underfitting", "Technical term in English"),
        ("hp_9", "Hyperparameter", "hyperparameter", "Technical term in English"),
        ("hp_10", "Cross Validation", "cross validation", "Technical term in English"),
        ("hp_11", "Model fit karta hai", "model fit karta hai", "Hinglish sentence"),
        ("hp_12", "Training data se patterns seekhta hai", "training data se patterns seekhta hai", "Hinglish sentence"),
        ("hp_13", "Features aur labels", "features aur labels", "Mixed terms"),
        ("hp_14", "Model ko train karte hain", "model ko train karte hain", "Hinglish sentence"),
        ("hp_15", "Prediction nikalte hain", "prediction nikalte hain", "Hinglish sentence"),
        ("hp_16", "Accuracy nikalte hain", "accuracy nikalte hain", "Mixed terms"),
        ("hp_17", "Data preprocessing karte hain", "data preprocessing karte hain", "Hinglish sentence"),
        ("hp_18", "Features scale karte hain", "features scale karte hain", "Mixed terms"),
        ("hp_19", "Train test split karte hain", "train test split karte hain", "Mixed terms"),
        ("hp_20", "Loss function minimize karte hain", "loss function minimize karte hain", "Mixed terms"),
        ("hp_21", "Weights update hote hain", "weights update hote hain", "Mixed terms"),
        ("hp_22", "Bias add karte hain", "bias add karte hain", "Mixed terms"),
        ("hp_23", "Activation function", "activation function", "Technical term in English"),
        ("hp_24", "Neural network", "neural network", "Technical term in English"),
        ("hp_25", "Backpropagation", "backpropagation", "Technical term in English"),
        ("hp_26", "Epochs", "epochs", "Technical term in English"),
        ("hp_27", "Batch size", "batch size", "Technical term in English"),
        ("hp_28", "Learning rate", "learning rate", "Technical term in English"),
        ("hp_29", "Convergence", "convergence", "Technical term in English"),
        ("hp_30", "Generalization", "generalization", "Technical term in English"),
    ]
    
    for pid, text, expected, note in pronunciations:
        cases.append(BenchmarkCase(
            id=pid,
            category=BenchmarkCategory.HINGLISH_PRONUNCIATION,
            input_data={"text": text, "note": note},
            expected_output={"pronunciation": expected},
            evaluation_criteria={"type": "pronunciation_accuracy", "threshold": 0.8},
            difficulty="beginner",
            tags=["pronunciation", "hinglish"],
        ))
    
    return cases


def create_answer_evaluation_benchmarks() -> list[BenchmarkCase]:
    """30 student-answer evaluation cases."""
    cases = []
    
    # Correct answers
    correct_answers = [
        ("ae_1", "Model learns from training data", "1.1", "correct"),
        ("ae_2", "From labelled examples", "1.1", "correct"),
        ("ae_3", "Training data", "1.1", "correct"),
        ("ae_4", "Traditional programming uses manual rules, ML learns from data", "1.2", "correct"),
        ("ae_5", "Supervised learning learns from labelled examples", "1.2", "correct"),
        ("ae_6", "Study hours", "1.3", "correct"),
        ("ae_7", "Marks", "1.3", "correct"),
        ("ae_8", "80 marks", "1.4", "correct"),
        ("ae_9", "y = 10x + 20, so 10*6 + 20 = 80", "1.4", "correct"),
        ("ae_10", "fit() trains the model", "1.5", "correct"),
        ("ae_11", "predict() uses the trained model", "1.5", "correct"),
        ("ae_12", "Classification predicts categories, regression predicts numbers", "2.1", "correct"),
        ("ae_13", "Clustering groups similar items without labels", "2.2", "correct"),
        ("ae_14", "RL learns from rewards and penalties", "2.3", "correct"),
        ("ae_15", "Impute with mean or drop rows", "3.1", "correct"),
    ]
    
    for aid, answer, subtopic, expected in correct_answers:
        cases.append(BenchmarkCase(
            id=aid,
            category=BenchmarkCategory.ANSWER_EVALUATION,
            input_data={"answer": answer, "subtopic": subtopic},
            expected_output={"classification": expected},
            evaluation_criteria={"type": "classification_accuracy"},
            difficulty="beginner",
            tags=["evaluation", "correct"],
        ))
    
    # Partially correct
    partial_answers = [
        ("ae_16", "Data", "1.1", "partially_correct"),
        ("ae_17", "Examples", "1.1", "partially_correct"),
        ("ae_18", "Learns from data", "1.1", "partially_correct"),
        ("ae_19", "Rules vs data", "1.2", "partially_correct"),
        ("ae_20", "Hours", "1.3", "partially_correct"),
        ("ae_21", "Some number", "1.4", "partially_correct"),
    ]
    
    for aid, answer, subtopic, expected in partial_answers:
        cases.append(BenchmarkCase(
            id=aid,
            category=BenchmarkCategory.ANSWER_EVALUATION,
            input_data={"answer": answer, "subtopic": subtopic},
            expected_output={"classification": expected},
            evaluation_criteria={"type": "classification_accuracy"},
            difficulty="beginner",
            tags=["evaluation", "partial"],
        ))
    
    # Incorrect answers
    incorrect_answers = [
        ("ae_22", "Model thinks like a human", "1.1", "incorrect"),
        ("ae_23", "ML doesn't need data", "1.1", "incorrect"),
        ("ae_24", "ML always gives correct answers", "1.1", "incorrect"),
        ("ae_25", "Traditional programming is better", "1.2", "incorrect"),
        ("ae_26", "Marks are the feature", "1.3", "incorrect"),
        ("ae_27", "100 marks", "1.4", "incorrect"),
        ("ae_28", "predict() trains the model", "1.5", "incorrect"),
        ("ae_29", "Unsupervised learning has labels", "2.2", "incorrect"),
        ("ae_30", "Test data used for training", "3.1", "incorrect"),
    ]
    
    for aid, answer, subtopic, expected in incorrect_answers:
        cases.append(BenchmarkCase(
            id=aid,
            category=BenchmarkCategory.ANSWER_EVALUATION,
            input_data={"answer": answer, "subtopic": subtopic},
            expected_output={"classification": expected},
            evaluation_criteria={"type": "classification_accuracy"},
            difficulty="beginner",
            tags=["evaluation", "incorrect"],
        ))
    
    return cases


def create_math_explanation_benchmarks() -> list[BenchmarkCase]:
    """20 mathematical explanation cases."""
    cases = []
    
    math_explanations = [
        ("me_1", "y = 10x + 20", "y equals ten x plus twenty"),
        ("me_2", "y = 10(6) + 20 = 80", "y equals ten times six plus twenty equals eighty"),
        ("me_3", "MSE = (1/n) Σ (yᵢ - ŷᵢ)²", "M S E equals one over n times sum of y i minus y hat i squared"),
        ("me_4", "∂MSE/∂w = -(2/n) Σ xᵢ(yᵢ - ŷᵢ)", "partial M S E by partial w equals minus two over n times sum of x i times y i minus y hat i"),
        ("me_5", "w ← w - α∇L(w)", "w gets w minus alpha times gradient of L of w"),
        ("me_6", "R² = 1 - SS_res/SS_tot", "R squared equals one minus S S residual over S S total"),
        ("me_7", "ŷ = Xw + b", "y hat equals X w plus b"),
        ("me_8", "w = (XᵀX)⁻¹Xᵀy", "w equals X transpose X inverse X transpose y"),
        ("me_9", "σ² = E[(X-μ)²]", "sigma squared equals expectation of X minus mu squared"),
        ("me_10", "P(A|B) = P(B|A)P(A)/P(B)", "P of A given B equals P of B given A times P of A over P of B"),
        ("me_11", "y = mx + c", "y equals m x plus c"),
        ("me_12", "∇f = (∂f/∂x₁, ∂f/∂x₂, ...)", "gradient f equals partial f partial x one, partial f partial x two"),
        ("me_13", "lim(h→0) (f(x+h)-f(x))/h", "limit as h approaches zero of f of x plus h minus f of x over h"),
        ("me_14", "a · b = Σ aᵢbᵢ", "a dot b equals sum of a i b i"),
        ("me_15", "||x|| = √(Σ xᵢ²)", "norm of x equals square root of sum of x i squared"),
        ("me_16", "e^(iπ) + 1 = 0", "e to the power of i pi plus one equals zero"),
        ("me_17", "∫ f(x) dx", "integral of f of x d x"),
        ("me_18", "∑_{i=1}^n x_i", "sum from i equals one to n of x i"),
        ("me_19", "x ∈ ℝ", "x in real numbers"),
        ("me_20", "A ⊆ B", "A subset of B"),
    ]
    
    for mid, latex, expected in math_explanations:
        cases.append(BenchmarkCase(
            id=mid,
            category=BenchmarkCategory.MATH_EXPLANATION,
            input_data={"latex": latex},
            expected_output={"spoken_form": expected},
            evaluation_criteria={"type": "spoken_accuracy", "threshold": 0.9},
            difficulty="intermediate",
            tags=["math", "pronunciation"],
        ))
    
    return cases


def create_interruption_resumption_benchmarks() -> list[BenchmarkCase]:
    """20 interruption and lesson-resumption cases."""
    cases = []
    
    interruptions = [
        ("ir_1", "pause teaching", "pause", "Teaching paused at current segment"),
        ("ir_2", "stop speaking", "pause", "Teaching paused at current segment"),
        ("ir_3", "hold on", "pause", "Teaching paused at current segment"),
        ("ir_4", "resume teaching", "resume", "Continues from paused segment"),
        ("ir_5", "start teaching", "resume", "Continues from paused segment"),
        ("ir_6", "repeat that", "repeat", "Repeats current segment"),
        ("ir_7", "repeat the line", "repeat", "Repeats current segment"),
        ("ir_8", "simpler", "simplify", "Provides simpler explanation"),
        ("ir_9", "explain it more simply", "simplify", "Provides simpler explanation"),
        ("ir_10", "give me an example", "example", "Provides additional example"),
        ("ir_11", "explain in hindi", "language_hindi", "Switches to Hindi"),
        ("ir_12", "explain in english", "language_english", "Switches to English"),
        ("ir_13", "explain in hinglish", "language_hinglish", "Switches to Hinglish"),
        ("ir_14", "skip this topic", "skip", "Advances to next subtopic"),
        ("ir_15", "next topic", "skip", "Advances to next topic"),
        ("ir_16", "quiz me", "quiz", "Starts quiz mode"),
        ("ir_17", "I didn't understand", "simplify", "Provides simpler explanation"),
        ("ir_18", "what does that mean", "simplify", "Provides simpler explanation"),
        ("ir_19", "can you show a diagram", "visual", "Shows visual aid"),
        ("ir_20", "go back to previous topic", "navigate_back", "Returns to previous topic"),
    ]
    
    for iid, input_text, expected_action, expected_state in interruptions:
        cases.append(BenchmarkCase(
            id=iid,
            category=BenchmarkCategory.INTERRUPTION_RESUMPTION,
            input_data={"user_input": input_text},
            expected_output={"action": expected_action, "state": expected_state},
            evaluation_criteria={"type": "action_matching"},
            difficulty="beginner",
            tags=["interruption", "control"],
        ))
    
    return cases


def create_visual_accuracy_benchmarks() -> list[BenchmarkCase]:
    """20 visual accuracy cases."""
    cases = []
    
    visuals = [
        ("va_1", "scatter_plot", "Study hours vs marks", 
         {"x": [1,2,3,4,5], "y": [30,40,50,60,70]}, "Correct training points"),
        ("va_2", "scatter_plot", "Regression line", 
         {"line_x": [0,8], "line_y": [20,100]}, "Correct line through origin+intercept"),
        ("va_3", "scatter_plot", "Prediction point at 6 hours", 
         {"prediction_x": 6, "prediction_y": 80}, "Correct prediction at 6 hours"),
        ("va_4", "comparison_table", "Traditional vs ML", 
         {"rows": [["Rules", "Manual", "Learned"]]}, "Correct comparison structure"),
        ("va_5", "formula_display", "y = 10x + 20", 
         {"latex": "y = 10x + 20"}, "Correct formula rendering"),
        ("va_6", "code_annotation", "LinearRegression code", 
         {"annotations": {5: "Train model"}}, "Correct line annotation"),
        ("va_7", "flowchart", "ML Pipeline", 
         {"steps": ["Data", "Train", "Predict"]}, "Correct flow direction"),
        ("va_8", "concept_map", "ML Concepts", 
         {"nodes": [{"id": "ml", "label": "ML"}]}, "Correct node structure"),
        ("va_9", "slider_demo", "Hours slider 0-8", 
         {"min": 0, "max": 8, "default": 6}, "Correct slider range"),
        ("va_10", "line_plot", "Learning curve", 
         {"lines": [{"x": [1,2,3], "y": [0.5,0.3,0.2]}]}, "Decreasing loss curve"),
        ("va_11", "bar_chart", "Feature importance", 
         {"labels": ["f1", "f2"], "values": [0.7, 0.3]}, "Correct bar heights"),
        ("va_12", "heatmap", "Correlation matrix", 
         {"matrix": [[1,0.8],[0.8,1]]}, "Symmetric matrix"),
        ("va_13", "decision_boundary", "Classification boundary", 
         {"boundary": "linear"}, "Correct boundary type"),
        ("va_14", "confusion_matrix", "2x2 matrix", 
         {"matrix": [[50,5],[3,42]]}, "Correct layout"),
        ("va_15", "scatter_plot", "Extrapolation warning", 
         {"prediction_x": 10}, "Shows extrapolation region"),
        ("va_16", "formula_display", "MSE formula", 
         {"latex": "\\frac{1}{n}\\sum (y_i - \\hat{y}_i)^2"}, "Correct LaTeX"),
        ("va_17", "code_annotation", "fit vs predict", 
         {"annotations": {4: "Create", 5: "Train", 6: "Predict"}}, "Correct annotations"),
        ("va_18", "slider_demo", "Real-time calculation", 
         {"formula": "10*x + 20"}, "Updates on slide"),
        ("va_19", "flowchart", "Traditional vs ML", 
         {"steps": ["Rules→Apply", "Data→Learn→Predict"]}, "Parallel flows"),
        ("va_20", "concept_map", "Terminology", 
         {"nodes": [{"label": "Feature"}, {"label": "Label"}]}, "Connected concepts"),
    ]
    
    for vid, vtype, title, data, expected in visuals:
        cases.append(BenchmarkCase(
            id=vid,
            category=BenchmarkCategory.VISUAL_ACCURACY,
            input_data={"type": vtype, "title": title, "data": data},
            expected_output={"validation": expected},
            evaluation_criteria={"type": "visual_validation", "threshold": 0.95},
            difficulty="beginner",
            tags=["visual", "accuracy"],
        ))
    
    return cases


def create_misconception_correction_benchmarks() -> list[BenchmarkCase]:
    """20 misconception correction cases."""
    cases = []
    
    misconceptions = [
        ("mc_1", "ML models think like humans", "1.1", 
         "ML learns mathematical patterns, not human-like reasoning"),
        ("mc_2", "ML always produces correct answers", "1.1",
         "Models can be wrong; they generalize from training data"),
        ("mc_3", "ML doesn't use code", "1.2",
         "ML uses code for algorithms, training, and inference"),
        ("mc_4", "Feature and label are the same", "1.3",
         "Features are inputs, labels are target outputs"),
        ("mc_5", "Training and testing use the same data", "1.3",
         "Must keep test data separate to evaluate generalization"),
        ("mc_6", "The line predicts actual exam results", "1.4",
         "Illustrative example only; doesn't predict real grades"),
        ("mc_7", "Extrapolation is always reliable", "1.4",
         "Extrapolation beyond training range is unreliable"),
        ("mc_8", "Zero training error means perfect model", "1.4",
         "Zero training error can mean overfitting; test error unknown"),
        ("mc_9", "Creating the model object trains it", "1.5",
         "fit() trains; creating model just initializes it"),
        ("mc_10", "predict() retrains the model", "1.5",
         "predict() uses trained model without retraining"),
        ("mc_11", "Unsupervised learning has labels", "2.2",
         "Unsupervised learning has NO labels by definition"),
        ("mc_12", "More features always better", "5.4",
         "Irrelevant features add noise; feature selection important"),
        ("mc_13", "High R² always means good model", "5.5",
         "High R² on training can be overfitting; need test R²"),
        ("mc_14", "Scaling test data independently", "3.2",
         "Must use training scaler parameters on test data"),
        ("mc_15", "Larger learning rate always converges faster", "4.3",
         "Too large causes divergence; need appropriate rate"),
        ("mc_16", "ML doesn't need data preprocessing", "3.0",
         "Raw data rarely works directly; cleaning/scaling essential"),
        ("mc_17", "All algorithms need feature scaling", "3.2",
         "Tree-based methods don't require scaling"),
        ("mc_18", "Test data can be used for tuning", "3.3",
         "Test data must remain completely unseen until final eval"),
        ("mc_19", "Overfitting means model is too simple", "15.0",
         "Overfitting = too complex, memorizes training data"),
        ("mc_20", "Underfitting means model is too complex", "15.0",
         "Underfitting = too simple, misses patterns in training data"),
    ]
    
    for mid, misconception, subtopic, correction in misconceptions:
        cases.append(BenchmarkCase(
            id=mid,
            category=BenchmarkCategory.MISCONCEPTION_CORRECTION,
            input_data={"misconception": misconception, "subtopic": subtopic},
            expected_output={"correction": correction},
            evaluation_criteria={"type": "correction_quality", "threshold": 0.8},
            difficulty="intermediate",
            tags=["misconception", "correction"],
        ))
    
    return cases


def get_all_benchmarks() -> list[BenchmarkCase]:
    """Get all benchmark cases."""
    all_cases = []
    all_cases.extend(create_technical_knowledge_benchmarks())
    all_cases.extend(create_hinglish_pronunciation_benchmarks())
    all_cases.extend(create_answer_evaluation_benchmarks())
    all_cases.extend(create_math_explanation_benchmarks())
    all_cases.extend(create_interruption_resumption_benchmarks())
    all_cases.extend(create_visual_accuracy_benchmarks())
    all_cases.extend(create_misconception_correction_benchmarks())
    return all_cases


def get_benchmarks_by_category(category: BenchmarkCategory) -> list[BenchmarkCase]:
    """Get benchmarks for a specific category."""
    return [c for c in get_all_benchmarks() if c.category == category]


# Summary statistics
BENCHMARK_STATS = {
    "total_cases": sum(len(fn()) for fn in [
        create_technical_knowledge_benchmarks,
        create_hinglish_pronunciation_benchmarks,
        create_answer_evaluation_benchmarks,
        create_math_explanation_benchmarks,
        create_interruption_resumption_benchmarks,
        create_visual_accuracy_benchmarks,
        create_misconception_correction_benchmarks,
    ]),
    "by_category": {
        "technical_knowledge": 50,
        "hinglish_pronunciation": 30,
        "answer_evaluation": 30,
        "math_explanation": 20,
        "interruption_resumption": 20,
        "visual_accuracy": 20,
        "misconception_correction": 20,
    },
}