"""Enhanced Student Assessment Engine - Semantic evaluation, misconception detection."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
from collections import defaultdict

from app.education.ml_knowledge_base import Subtopic


class AssessmentResult(Enum):
    CORRECT = "correct"
    PARTIALLY_CORRECT = "partially_correct"
    INCORRECT = "incorrect"
    UNCERTAIN = "uncertain"
    OFF_TOPIC = "off_topic"
    NO_ANSWER = "no_answer"


@dataclass
class EvaluationDetail:
    """Detailed evaluation result."""
    result: AssessmentResult
    confidence: float  # 0.0 to 1.0
    matched_concepts: list[str] = field(default_factory=list)
    missing_concepts: list[str] = field(default_factory=list)
    incorrect_claims: list[str] = field(default_factory=list)
    detected_misconceptions: list[str] = field(default_factory=list)
    feedback: str = ""
    follow_up_question: Optional[str] = None
    mastery_delta: float = 0.0  # Change in mastery estimate


@dataclass
class StudentAnswer:
    """Student's answer with metadata."""
    text: str
    subtopic_id: str
    question_id: str
    timestamp: float
    language: str = "hinglish"
    response_time_sec: float = 0.0


class SemanticEvaluator:
    """Evaluates student answers using semantic matching."""
    
    def __init__(self):
        self.concept_keywords = self._build_concept_keywords()
        self.misconception_patterns = self._build_misconception_patterns()
        self.negation_patterns = [
            r'\b(not|no|never|don\'t|doesn\'t|didn\'t|won\'t|wouldn\'t|can\'t|cannot)\b',
            r'\b(incorrect|wrong|false|mistake)\b',
        ]
    
    def _build_concept_keywords(self) -> dict[str, dict[str, list[str]]]:
        """Build keyword mappings for each concept."""
        return {
            "1.1": {  # What is ML
                "training_data": ["training data", "labelled examples", "examples", "data", "photos", "images", "labels"],
                "patterns": ["patterns", "learn", "learns", "learning"],
                "model": ["model", "algorithm", "system"],
                "prediction": ["predict", "prediction", "guess", "estimate"],
            },
            "1.2": {  # Traditional vs ML
                "rules": ["rules", "manual", "manually", "write", "explicit"],
                "learned": ["learn", "learned", "data", "examples", "automatic"],
                "calculator": ["calculator", "addition", "arithmetic"],
                "spam": ["spam", "email", "filter", "classifier"],
            },
            "1.3": {  # Terminology
                "dataset": ["dataset", "collection", "data"],
                "feature": ["feature", "input", "property", "characteristic"],
                "label": ["label", "target", "answer", "output", "correct"],
                "algorithm": ["algorithm", "method", "procedure", "technique"],
                "model": ["model", "representation", "learned"],
                "training": ["training", "learning", "fit"],
                "testing": ["testing", "evaluation", "unseen", "held-out"],
                "prediction": ["prediction", "output", "estimate"],
                "inference": ["inference", "using", "apply", "deploy"],
            },
            "1.4": {  # Practical example
                "formula": ["y = 10x + 20", "10x + 20", "ten x plus twenty"],
                "slope": ["slope", "10", "ten", "coefficient"],
                "intercept": ["intercept", "20", "twenty", "constant"],
                "extrapolation": ["extrapolation", "outside", "range", "beyond"],
                "prediction_80": ["80", "eighty"],
            },
            "1.5": {  # First Python program
                "fit": ["fit", "train", "learn", "training"],
                "predict": ["predict", "prediction", "inference"],
                "coefficients": ["coef", "coefficient", "slope", "intercept"],
                "sklearn": ["sklearn", "scikit", "linear_model", "LinearRegression"],
            },
        }
    
    def _build_misconception_patterns(self) -> dict[str, list[dict]]:
        """Build misconception detection patterns."""
        return {
            "1.1": [
                {"pattern": r"\b(think|thinks|thinking|brain|mind|conscious|understand)\b", 
                 "misconception": "ML models think like humans"},
                {"pattern": r"\b(always|never wrong|perfect|100%|guaranteed)\b",
                 "misconception": "ML always produces correct answers"},
            ],
            "1.2": [
                {"pattern": r"\b(no code|without code|not programming)\b",
                 "misconception": "ML doesn't use code"},
            ],
            "1.3": [
                {"pattern": r"\b(feature.*label|label.*feature|same thing)\b",
                 "misconception": "Feature and label are the same"},
                {"pattern": r"\b(same data|training.*testing|test.*training)\b",
                 "misconception": "Training and testing use the same data"},
            ],
            "1.4": [
                {"pattern": r"\b(actual|real|true|exact|predict.*grade|predict.*mark)\b",
                 "misconception": "The line predicts actual exam results"},
                {"pattern": r"\b(extrapolation.*reliable|always.*extrapolate|extrapolation.*good)\b",
                 "misconception": "Extrapolation is always reliable"},
                {"pattern": r"\b(zero error|perfect fit|no error)\b",
                 "misconception": "Zero training error means perfect model"},
            ],
            "1.5": [
                {"pattern": r"\b(creat.*model.*train|model.*learn.*creat|instantiate.*train)\b",
                 "misconception": "Creating the model object trains it"},
                {"pattern": r"\b(predict.*train|predict.*fit|retrain.*predict)\b",
                 "misconception": "predict() retrains the model"},
            ],
        }
    
    def evaluate(self, answer: StudentAnswer, subtopic: Subtopic) -> EvaluationDetail:
        """Evaluate a student answer."""
        text = answer.text.lower().strip()
        
        # Handle no answer
        if not text or text in ["i don't know", "idk", "pass", "skip", "no idea"]:
            return EvaluationDetail(
                result=AssessmentResult.NO_ANSWER,
                confidence=0.9,
                feedback=self._get_no_answer_feedback(subtopic),
                follow_up_question=subtopic.assessment_questions[0].get("question") if subtopic.assessment_questions else None,
            )
        
        # Check for negation (might indicate uncertainty or wrong answer)
        has_negation = any(re.search(p, text) for p in self.negation_patterns)
        
        # Get expected concepts for this subtopic
        expected_concepts = self.concept_keywords.get(subtopic.id, {})
        
        # Match concepts
        matched = []
        missing = []
        for concept, keywords in expected_concepts.items():
            if any(kw in text for kw in keywords):
                matched.append(concept)
            else:
                missing.append(concept)
        
        # Check for misconceptions
        detected_misconceptions = []
        for misc in self.misconception_patterns.get(subtopic.id, []):
            if re.search(misc["pattern"], text):
                detected_misconceptions.append(misc["misconception"])
        
        # Check for incorrect claims (statements that contradict known facts)
        incorrect_claims = self._detect_incorrect_claims(text, subtopic)
        
        # Determine result
        result, confidence = self._determine_result(
            matched, missing, detected_misconceptions, incorrect_claims, 
            has_negation, subtopic
        )
        
        # Generate feedback
        feedback = self._generate_feedback(
            result, matched, missing, detected_misconceptions, 
            incorrect_claims, subtopic
        )
        
        # Generate follow-up if needed
        follow_up = None
        if result in (AssessmentResult.INCORRECT, AssessmentResult.PARTIALLY_CORRECT, AssessmentResult.UNCERTAIN):
            follow_up = self._generate_follow_up(missing, detected_misconceptions, subtopic)
        
        # Calculate mastery delta
        mastery_delta = self._calculate_mastery_delta(result, confidence)
        
        return EvaluationDetail(
            result=result,
            confidence=confidence,
            matched_concepts=matched,
            missing_concepts=missing,
            incorrect_claims=incorrect_claims,
            detected_misconceptions=detected_misconceptions,
            feedback=feedback,
            follow_up_question=follow_up,
            mastery_delta=mastery_delta,
        )
    
    def _determine_result(self, matched: list, missing: list, 
                          misconceptions: list, incorrect: list,
                          has_negation: bool, subtopic: Subtopic) -> tuple[AssessmentResult, float]:
        """Determine assessment result from matched concepts."""
        total_expected = len(self.concept_keywords.get(subtopic.id, {}))
        matched_count = len(matched)
        
        # Strong misconception detected
        if misconceptions:
            return AssessmentResult.INCORRECT, 0.85
        
        # Incorrect factual claims
        if incorrect:
            return AssessmentResult.INCORRECT, 0.8
        
        # No meaningful content
        if matched_count == 0:
            return AssessmentResult.INCORRECT, 0.7
        
        # Partial match
        if matched_count < total_expected * 0.5:
            return AssessmentResult.PARTIALLY_CORRECT, 0.6
        
        # Good match
        if matched_count >= total_expected * 0.7:
            return AssessmentResult.CORRECT, 0.85
        
        # Ambiguous - has some keywords but unclear
        if has_negation or any(w in " ".join(matched) for w in ["maybe", "think", "guess", "probably"]):
            return AssessmentResult.UNCERTAIN, 0.5
        
        return AssessmentResult.PARTIALLY_CORRECT, 0.65
    
    def _detect_incorrect_claims(self, text: str, subtopic: Subtopic) -> list[str]:
        """Detect factually incorrect claims."""
        incorrect = []
        
        # Subtopic-specific incorrect claims
        if subtopic.id == "1.4":
            if "actual" in text and ("grade" in text or "mark" in text or "result" in text):
                incorrect.append("Claims model predicts actual exam results")
            if "perfect" in text or "exact" in text:
                incorrect.append("Claims model gives exact predictions")
        
        if subtopic.id == "1.5":
            if "model.predict" in text and ("train" in text or "fit" in text or "learn" in text):
                incorrect.append("Claims predict() retrains the model")
        
        return incorrect
    
    def _generate_feedback(self, result: AssessmentResult, matched: list, missing: list,
                           misconceptions: list, incorrect: list, subtopic: Subtopic) -> str:
        """Generate constructive feedback."""
        if result == AssessmentResult.CORRECT:
            explanations = {
                "1.1": "Sahi! Model training data se patterns learn karta hai.",
                "1.2": "Bilkul sahi! Traditional programming mein rules likhte hain, ML mein data se learn hota hai.",
                "1.3": "Theek hai! Ye terms ML ke building blocks hain.",
                "1.4": "Correct! y = 10x + 20 formula se 6 hours ke liye 80 marks aate hain.",
                "1.5": "Sahi jawab! fit() training karta hai, predict() naye data par use hota hai.",
            }
            return explanations.get(subtopic.id, "Sahi jawab! Bahut badhiya.")
        
        elif result == AssessmentResult.PARTIALLY_CORRECT:
            feedback = "Thoda sahi, thoda incomplete. "
            if missing:
                feedback += f"Ye concepts add karo: {', '.join(missing[:2])}. "
            feedback += subtopic.definition[:150] + " "
            feedback += "Ek baar aur try karo."
            return feedback
        
        elif result == AssessmentResult.INCORRECT:
            feedback = "Let's correct that. "
            if misconceptions:
                feedback += f"Common confusion: {misconceptions[0]}. "
            if incorrect:
                feedback += f"Note: {incorrect[0]}. "
            feedback += subtopic.definition + " "
            
            # Add relevant example
            if subtopic.teaching_segments:
                for seg in subtopic.teaching_segments:
                    if seg.type.value == "example" or seg.type.value == "worked_example":
                        feedback += seg.content[:200]
                        break
            
            return feedback
        
        elif result == AssessmentResult.UNCERTAIN:
            return "Answer thoda unclear hai. Could you explain in another way? " + subtopic.assessment_questions[0].get("question", "")
        
        else:  # NO_ANSWER
            return self._get_no_answer_feedback(subtopic)
    
    def _get_no_answer_feedback(self, subtopic: Subtopic) -> str:
        """Feedback for no answer."""
        return (
            "Koi baat nahi! " + subtopic.definition + " " +
            (subtopic.teaching_segments[0].content[:200] if subtopic.teaching_segments else "") +
            " Ab dobara try karo: " + (subtopic.assessment_questions[0].get("question", "") if subtopic.assessment_questions else "")
        )
    
    def _generate_follow_up(self, missing: list, misconceptions: list, subtopic: Subtopic) -> str:
        """Generate follow-up question."""
        if misconceptions:
            return f"Samjha? {misconceptions[0]} - ye galat hai. Sahi concept ye hai: {subtopic.definition[:100]}"
        
        if missing:
            return f"Ek cheez missing thi: {missing[0]}. Ye kya hota hai?"
        
        return subtopic.assessment_questions[0].get("question", "") if subtopic.assessment_questions else ""
    
    def _calculate_mastery_delta(self, result: AssessmentResult, confidence: float) -> float:
        """Calculate change in mastery estimate."""
        deltas = {
            AssessmentResult.CORRECT: 0.15 * confidence,
            AssessmentResult.PARTIALLY_CORRECT: 0.05 * confidence,
            AssessmentResult.INCORRECT: -0.1 * confidence,
            AssessmentResult.UNCERTAIN: 0.0,
            AssessmentResult.NO_ANSWER: -0.05,
        }
        return deltas.get(result, 0.0)


class AdaptiveQuestionSelector:
    """Selects questions based on student mastery and weak areas."""
    
    def __init__(self):
        self.question_history: dict[str, list[dict]] = defaultdict(list)
    
    def select_question(self, subtopic: Subtopic, mastery: float, 
                        weak_concepts: list[str], asked_questions: set) -> Optional[dict]:
        """Select the most appropriate question."""
        questions = subtopic.assessment_questions
        if not questions:
            return None
        
        # Filter out recently asked
        available = [q for q in questions if q.get("id", q.get("question", "")) not in asked_questions]
        if not available:
            available = questions  # Reset if all asked
        
        # Prefer questions targeting weak concepts
        for q in available:
            q_concepts = q.get("concepts", [])
            if any(wc in q_concepts for wc in weak_concepts):
                return q
        
        # Adapt difficulty based on mastery
        if mastery < 0.4:
            # Low mastery - use easier questions
            easy = [q for q in available if q.get("difficulty") == "beginner"]
            if easy:
                return easy[0]
        elif mastery > 0.7:
            # High mastery - use harder questions
            hard = [q for q in available if q.get("difficulty") in ("intermediate", "advanced")]
            if hard:
                return hard[0]
        
        return available[0]
    
    def record_attempt(self, subtopic_id: str, question: dict, result: AssessmentResult):
        """Record question attempt."""
        self.question_history[subtopic_id].append({
            "question": question.get("question", ""),
            "result": result.value,
            "timestamp": __import__('time').time(),
        })


class AssessmentEngine:
    """Main assessment engine combining evaluation and question selection."""
    
    def __init__(self):
        self.evaluator = SemanticEvaluator()
        self.selector = AdaptiveQuestionSelector()
        self.mastery_tracker: dict[str, float] = defaultdict(float)
        self.attempt_counts: dict[str, int] = defaultdict(int)
    
    def assess(self, answer: StudentAnswer, subtopic: Subtopic) -> EvaluationDetail:
        """Assess a student answer."""
        detail = self.evaluator.evaluate(answer, subtopic)
        
        # Update mastery
        subtopic_id = subtopic.id
        self.mastery_tracker[subtopic_id] = max(0.0, min(1.0, 
            self.mastery_tracker[subtopic_id] + detail.mastery_delta))
        self.attempt_counts[subtopic_id] += 1
        
        # Record for question selection
        self.selector.record_attempt(subtopic_id, 
            {"question": answer.text}, detail.result)
        
        return detail
    
    def get_next_question(self, subtopic: Subtopic) -> Optional[dict]:
        """Get next adaptive question."""
        mastery = self.mastery_tracker.get(subtopic.id, 0.5)
        weak = self._get_weak_concepts(subtopic)
        asked = set(h["question"] for h in self.selector.question_history.get(subtopic.id, []))
        
        return self.selector.select_question(subtopic, mastery, weak, asked)
    
    def _get_weak_concepts(self, subtopic: Subtopic) -> list[str]:
        """Identify weak concepts from history."""
        weak = []
        history = self.selector.question_history.get(subtopic.id, [])
        
        concept_performance = defaultdict(lambda: {"correct": 0, "total": 0})
        
        for h in history:
            # Would need question-to-concept mapping
            pass
        
        for concept, perf in concept_performance.items():
            if perf["total"] > 0 and perf["correct"] / perf["total"] < 0.5:
                weak.append(concept)
        
        return weak
    
    def get_mastery(self, subtopic_id: str) -> float:
        """Get current mastery estimate."""
        return self.mastery_tracker.get(subtopic_id, 0.5)
    
    def get_session_stats(self) -> dict:
        """Get session statistics."""
        return {
            "mastery": dict(self.mastery_tracker),
            "attempts": dict(self.attempt_counts),
            "total_questions": sum(self.attempt_counts.values()),
        }


# Global instance
ASSESSMENT_ENGINE = AssessmentEngine()


def create_student_answer(text: str, subtopic_id: str, question_id: str, 
                          language: str = "hinglish", response_time: float = 0.0) -> StudentAnswer:
    """Factory for StudentAnswer."""
    import time
    return StudentAnswer(
        text=text,
        subtopic_id=subtopic_id,
        question_id=question_id,
        timestamp=time.time(),
        language=language,
        response_time_sec=response_time,
    )