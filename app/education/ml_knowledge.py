"""Concise local retrieval for course questions. No web requests or model history."""

import re

from app.education.ml_course import LESSONS, MODULES, TERMS

BRIEFS = (
    LESSONS[0].definition,
    "Supervised learning uses targets, unsupervised learning finds structure without target labels, and reinforcement learning uses rewards.",
    "Preprocessing prepares raw inputs. Fit transformations only on the training split and apply them unchanged to held-out data.",
    "Vectors represent features, probability describes uncertainty and calculus helps optimize losses.",
    "Linear regression predicts a numerical value with a weighted sum and an intercept.",
    "Logistic regression maps a score to a probability for binary classification using a sigmoid.",
    "K-nearest neighbors predicts from nearby training examples. Scaling matters because distances depend on units.",
    "A decision tree splits examples using feature tests and predicts at a leaf.",
    "A random forest combines randomized decision trees to reduce variance.",
    "A support vector machine learns a separating boundary with a large margin in feature space.",
    "Naive Bayes uses Bayes' rule with a conditional independence assumption for features given the class.",
    "K-means alternates assigning points to the nearest centroid and updating centroid means.",
    "Principal component analysis projects centered data onto orthogonal directions of high variance.",
    "Model evaluation measures performance on held-out data with metrics appropriate to the task.",
    "Overfitting means learning training-specific patterns that generalize poorly. Underfitting means missing important structure even in training.",
    "Feature engineering creates useful inputs from raw observations without using unavailable future information.",
    "Hyperparameter tuning compares settings on validation data. Keep the final test set separate.",
    "Ensemble learning combines predictions from multiple models.",
    "In Python, fit a preprocessing pipeline on training data and predict on separate rows.",
    "An end-to-end project defines the task, collects data, fits a baseline, validates it and monitors changes after deployment.",
)
ALIASES = (
    "ml|machine learning",
    "learning types",
    "preprocessing",
    "ml maths",
    "ols",
    "logistic classifier",
    "knn",
    "decision tree",
    "random forests",
    "svm",
    "naive bayes classifier",
    "k means",
    "pca",
    "evaluation",
    "overfitting|underfitting",
    "engineered features",
    "tuning",
    "ensemble",
    "ml in python",
    "ml project",
)
EXTRA = {
    "supervised learning": "Supervised learning fits a mapping from features to known target labels.",
    "unsupervised learning": "Unsupervised learning looks for structure without target labels.",
    "reinforcement learning": "In reinforcement learning a policy learns from rewards received during interactions.",
    "classification": "Classification predicts a category such as cat or dog.",
    "regression": "Regression estimates a numerical target such as a temperature.",
    "test set": "The test set contains held-out examples for final evaluation.",
    "validation set": "Use the validation set to choose between models or settings.",
    "data leakage": "Data leakage occurs when training uses information that should be unavailable, making evaluation misleading.",
    "accuracy": "Accuracy is the fraction of predictions that are correct.",
    "precision": "Precision is the fraction of predicted positives that are true positives, when the denominator is nonzero.",
    "recall": "Recall is the fraction of actual positives identified correctly, when positives exist.",
    "loss": "A loss measures prediction error or another cost during optimization.",
    "gradient descent": "Gradient descent steps opposite the gradient to reduce a differentiable objective.",
    "learning rate": "The learning rate scales the size of an optimization step.",
    "intercept": "The intercept is the prediction at zero input. Here it is twenty marks.",
    "slope": "The slope describes change per unit of input. Here it is ten marks per hour.",
    "extrapolation": "Extrapolation predicts outside the training range, such as six hours in this dataset.",
    "residual": "A residual is the observed target minus the predicted value.",
    "fit": "Fit estimates model parameters from training examples.",
    "predict": "Predict applies the fitted model to new inputs without retraining it.",
    "fit and predict": "Fit learns parameters from examples. Predict uses those parameters to estimate outputs for new inputs.",
}


def key(s):
    return " ".join(re.sub("[^a-z0-9 ]", " ", s.lower()).split())


INDEX = {key(k): v for k, v in (*TERMS, *EXTRA.items())}
for module, brief, aliases in zip(MODULES, BRIEFS, ALIASES, strict=True):
    for alias in (module, *aliases.split("|")):
        INDEX[key(alias)] = brief


def lookup(text):
    phrase = re.sub(
        r"^(?:please )?(?:what (?:is|are)|define|explain|tell me about|what do you mean by|what is the difference between|difference between) (?:a |an |the )?",
        "",
        key(text),
    )
    return INDEX.get(
        phrase.replace("difference between fit and predict", "fit and predict").replace(
            "fit vs predict", "fit and predict"
        )
    )
