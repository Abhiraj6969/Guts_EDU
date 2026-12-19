"""Adaptive Learning Engine - Topic mastery, personalized pacing, intervention."""

from __future__ import annotations

import time
import json
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum
from collections import defaultdict
from pathlib import Path

from app.education.ml_knowledge_base import Subject, Module, Topic, Subtopic, Difficulty, ML_SUBJECT
from app.education.enhanced_assessment import AssessmentEngine, ASSESSMENT_ENGINE


class LearningMode(Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    REVIEW = "review"
    QUIZ = "quiz"


class InterventionType(Enum):
    REPEAT = "repeat"
    SIMPLIFY = "simplify"
    EXAMPLE = "example"
    VISUAL = "visual"
    PRACTICE = "practice"
    PREREQUISITE = "prerequisite"
    SKIP = "skip"
    BREAK = "break"


@dataclass
class MasteryRecord:
    """Mastery record for a subtopic."""
    subtopic_id: str
    mastery: float = 0.5  # 0.0 to 1.0
    confidence: float = 0.5  # How confident we are in the estimate
    attempts: int = 0
    correct: int = 0
    last_practiced: float = 0
    review_due: float = 0
    weak_concepts: list[str] = field(default_factory=list)
    strong_concepts: list[str] = field(default_factory=list)


@dataclass
class LearningState:
    """Complete learning state for a student."""
    student_id: str
    subject_id: str
    current_module: str = "1"
    current_topic: str = "introduction-to-ml"
    current_subtopic: str = "1.1"
    current_segment: int = 0
    mode: LearningMode = LearningMode.BEGINNER
    language: str = "hinglish"
    
    # Mastery tracking
    mastery_records: dict[str, MasteryRecord] = field(default_factory=dict)
    
    # Session tracking
    session_start: float = field(default_factory=time.time)
    total_study_time: float = 0
    segments_completed: int = 0
    questions_answered: int = 0
    questions_correct: int = 0
    
    # Intervention tracking
    interventions_used: list[str] = field(default_factory=list)
    last_intervention: Optional[InterventionType] = None
    intervention_count: int = 0
    
    # Preferences
    preferred_pace: float = 1.0  # 0.5 to 2.0
    auto_advance: bool = True
    show_visuals: bool = True
    voice_enabled: bool = True


class AdaptiveLearningEngine:
    """Manages adaptive learning flow based on mastery and performance."""
    
    def __init__(self, student_id: str = "default"):
        self.student_id = student_id
        self.subject = ML_SUBJECT
        self.state = LearningState(student_id=student_id, subject_id="machine-learning")
        self.assessment_engine = ASSESSMENT_ENGINE
        self.intervention_callbacks: dict[InterventionType, Callable] = {}
        self.data_dir = Path("data/adaptive")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._load_state()
    
    def _load_state(self):
        """Load learning state from disk."""
        state_file = self.data_dir / f"{self.student_id}_state.json"
        if state_file.exists():
            try:
                with open(state_file) as f:
                    data = json.load(f)
                
                # Restore state
                self.state.current_module = data.get("current_module", "1")
                self.state.current_topic = data.get("current_topic", "introduction-to-ml")
                self.state.current_subtopic = data.get("current_subtopic", "1.1")
                self.state.current_segment = data.get("current_segment", 0)
                self.state.mode = LearningMode(data.get("mode", "beginner"))
                self.state.language = data.get("language", "hinglish")
                self.state.total_study_time = data.get("total_study_time", 0)
                self.state.segments_completed = data.get("segments_completed", 0)
                self.state.questions_answered = data.get("questions_answered", 0)
                self.state.questions_correct = data.get("questions_correct", 0)
                self.state.preferred_pace = data.get("preferred_pace", 1.0)
                self.state.auto_advance = data.get("auto_advance", True)
                self.state.show_visuals = data.get("show_visuals", True)
                self.state.voice_enabled = data.get("voice_enabled", True)
                
                # Restore mastery records
                for sid, record in data.get("mastery_records", {}).items():
                    self.state.mastery_records[sid] = MasteryRecord(**record)
                    
            except Exception:
                pass  # Start fresh on error
    
    def save_state(self):
        """Save learning state to disk."""
        state_file = self.data_dir / f"{self.student_id}_state.json"
        try:
            data = {
                "current_module": self.state.current_module,
                "current_topic": self.state.current_topic,
                "current_subtopic": self.state.current_subtopic,
                "current_segment": self.state.current_segment,
                "mode": self.state.mode.value,
                "language": self.state.language,
                "total_study_time": self.state.total_study_time,
                "segments_completed": self.state.segments_completed,
                "questions_answered": self.state.questions_answered,
                "questions_correct": self.state.questions_correct,
                "preferred_pace": self.state.preferred_pace,
                "auto_advance": self.state.auto_advance,
                "show_visuals": self.state.show_visuals,
                "voice_enabled": self.state.voice_enabled,
                "mastery_records": {
                    sid: {
                        "subtopic_id": r.subtopic_id,
                        "mastery": r.mastery,
                        "confidence": r.confidence,
                        "attempts": r.attempts,
                        "correct": r.correct,
                        "last_practiced": r.last_practiced,
                        "review_due": r.review_due,
                        "weak_concepts": r.weak_concepts,
                        "strong_concepts": r.strong_concepts,
                    }
                    for sid, r in self.state.mastery_records.items()
                },
            }
            with open(state_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
    
    def get_current_subtopic(self) -> Optional[Subtopic]:
        """Get current subtopic from state."""
        module = self._get_module(self.state.current_module)
        if not module:
            return None
        topic = self._get_topic(module, self.state.current_topic)
        if not topic:
            return None
        return self._get_subtopic(topic, self.state.current_subtopic)
    
    def _get_module(self, module_id: str) -> Optional[Module]:
        for m in self.subject.modules:
            if m.id == module_id:
                return m
        return None
    
    def _get_topic(self, module: Module, topic_id: str) -> Optional[Topic]:
        for t in module.topics:
            if t.id == topic_id:
                return t
        return None
    
    def _get_subtopic(self, topic: Topic, subtopic_id: str) -> Optional[Subtopic]:
        for s in topic.subtopics:
            if s.id == subtopic_id:
                return s
        return None
    
    def record_segment_completion(self, subtopic_id: str, segment_index: int):
        """Record completion of a teaching segment."""
        self.state.segments_completed += 1
        self.state.current_segment = segment_index + 1
        self.save_state()
    
    def record_assessment(self, subtopic_id: str, result, mastery_delta: float):
        """Record assessment result and update mastery."""
        if subtopic_id not in self.state.mastery_records:
            self.state.mastery_records[subtopic_id] = MasteryRecord(subtopic_id=subtopic_id)
        
        record = self.state.mastery_records[subtopic_id]
        record.attempts += 1
        record.last_practiced = time.time()
        
        if result.value == "correct":
            record.correct += 1
            self.state.questions_correct += 1
        
        self.state.questions_answered += 1
        
        # Update mastery with Bayesian-style update
        # Weight by confidence and number of attempts
        weight = min(1.0, record.attempts / 5.0)  # More weight as we get more data
        record.mastery = max(0.0, min(1.0, record.mastery + mastery_delta * weight))
        record.confidence = min(1.0, record.confidence + 0.1 * weight)
        
        # Schedule review based on mastery (spaced repetition)
        if record.mastery < 0.6:
            # Soon review for weak areas
            record.review_due = time.time() + 3600  # 1 hour
        elif record.mastery < 0.8:
            record.review_due = time.time() + 86400  # 1 day
        else:
            record.review_due = time.time() + 604800  # 1 week
        
        self.save_state()
    
    def check_interventions_needed(self) -> list[InterventionType]:
        """Check if any interventions are needed."""
        interventions = []
        subtopic = self.get_current_subtopic()
        
        if not subtopic:
            return interventions
        
        record = self.state.mastery_records.get(subtopic.id)
        
        if not record:
            return interventions
        
        # Low mastery after multiple attempts
        if record.attempts >= 3 and record.mastery < 0.4:
            interventions.append(InterventionType.SIMPLIFY)
        
        # Repeated failures
        if record.attempts >= 5 and record.correct == 0:
            interventions.append(InterventionType.PREREQUISITE)
        
        # Low confidence
        if record.confidence < 0.3 and record.attempts >= 2:
            interventions.append(InterventionType.EXAMPLE)
        
        # Visual learner struggling
        if record.attempts >= 2 and record.mastery < 0.5 and self.state.show_visuals:
            interventions.append(InterventionType.VISUAL)
        
        # Time-based break
        session_time = time.time() - self.state.session_start
        if session_time > 2700 and self.state.intervention_count == 0:  # 45 min
            interventions.append(InterventionType.BREAK)
        
        return interventions
    
    def apply_intervention(self, intervention: InterventionType) -> dict:
        """Apply an intervention and return guidance."""
        self.state.interventions_used.append(intervention.value)
        self.state.last_intervention = intervention
        self.state.intervention_count += 1
        
        guidance = {
            InterventionType.REPEAT: {
                "action": "repeat_current_segment",
                "message": "Let me repeat that explanation.",
                "speech_adjustment": {"speed_factor": 0.9, "pause_factor": 1.2},
            },
            InterventionType.SIMPLIFY: {
                "action": "simplify_explanation",
                "message": "Let me explain that more simply with a familiar analogy.",
                "speech_adjustment": {"speed_factor": 0.8, "pause_factor": 1.5},
                "content_adjustment": "use_beginner_language",
            },
            InterventionType.EXAMPLE: {
                "action": "provide_additional_example",
                "message": "Let me give you another concrete example.",
                "content_adjustment": "add_worked_example",
            },
            InterventionType.VISUAL: {
                "action": "show_visual_aid",
                "message": "Let me show you a visual representation.",
                "visual_trigger": True,
            },
            InterventionType.PRACTICE: {
                "action": "start_practice_mode",
                "message": "Let's do a quick practice exercise.",
                "mode_change": LearningMode.QUIZ,
            },
            InterventionType.PREREQUISITE: {
                "action": "review_prerequisite",
                "message": "This builds on a previous concept. Let me review that first.",
                "navigation": "go_to_prerequisite",
            },
            InterventionType.SKIP: {
                "action": "skip_to_next",
                "message": "We can come back to this later. Let's move on.",
                "navigation": "advance",
            },
            InterventionType.BREAK: {
                "action": "suggest_break",
                "message": "You've been studying for a while. Want to take a short break?",
                "pause_session": True,
            },
        }
        
        self.save_state()
        return guidance.get(intervention, {})
    
    def should_advance(self) -> bool:
        """Determine if student should advance to next segment/topic."""
        if not self.state.auto_advance:
            return False
        
        subtopic = self.get_current_subtopic()
        if not subtopic:
            return False
        
        record = self.state.mastery_records.get(subtopic.id)
        
        if not record:
            return True  # No data yet, allow advance
        
        # Advance if mastery is sufficient
        if record.mastery >= 0.7 and record.confidence >= 0.5:
            return True
        
        # Advance if minimum attempts met and not struggling
        if record.attempts >= 2 and record.mastery >= 0.5:
            return True
        
        return False
    
    def advance(self) -> bool:
        """Advance to next segment/topic/module."""
        subtopic = self.get_current_subtopic()
        if not subtopic:
            return False
        
        topic = self._get_topic(self._get_module(self.state.current_module), self.state.current_topic)
        if not topic:
            return False
        
        # Next segment
        if self.state.current_segment + 1 < len(subtopic.teaching_segments):
            self.state.current_segment += 1
            self.save_state()
            return True
        
        # Next subtopic
        subtopic_ids = [s.id for s in topic.subtopics]
        current_idx = subtopic_ids.index(subtopic.id) if subtopic.id in subtopic_ids else -1
        
        if current_idx + 1 < len(subtopic_ids):
            self.state.current_subtopic = subtopic_ids[current_idx + 1]
            self.state.current_segment = 0
            self.save_state()
            return True
        
        # Next topic
        module = self._get_module(self.state.current_module)
        if not module:
            return False
        
        topic_ids = [t.id for t in module.topics]
        current_topic_idx = topic_ids.index(self.state.current_topic) if self.state.current_topic in topic_ids else -1
        
        if current_topic_idx + 1 < len(topic_ids):
            self.state.current_topic = topic_ids[current_topic_idx + 1]
            next_topic = module.topics[current_topic_idx + 1]
            self.state.current_subtopic = next_topic.subtopics[0].id
            self.state.current_segment = 0
            self.save_state()
            return True
        
        # Next module
        module_ids = [m.id for m in self.subject.modules]
        current_module_idx = module_ids.index(self.state.current_module) if self.state.current_module in module_ids else -1
        
        if current_module_idx + 1 < len(module_ids):
            self.state.current_module = module_ids[current_module_idx + 1]
            next_module = self.subject.modules[current_module_idx + 1]
            self.state.current_topic = next_module.topics[0].id
            self.state.current_subtopic = next_module.topics[0].subtopics[0].id
            self.state.current_segment = 0
            self.save_state()
            return True
        
        return False  # Course complete
    
    def get_personalized_pace(self) -> dict:
        """Get personalized pacing parameters."""
        subtopic = self.get_current_subtopic()
        if not subtopic:
            return {"speed_factor": 1.0, "pause_factor": 1.0}
        
        record = self.state.mastery_records.get(subtopic.id)
        
        base_speed = self.state.preferred_pace
        
        if record:
            # Slow down for difficult concepts
            if subtopic.difficulty == Difficulty.ADVANCED:
                base_speed *= 0.8
            
            # Slow down if struggling
            if record.mastery < 0.5:
                base_speed *= 0.85
            
            # Speed up if mastered
            if record.mastery > 0.85:
                base_speed *= 1.15
        
        pause_factor = 1.0 / base_speed
        
        return {
            "speed_factor": max(0.7, min(1.5, base_speed)),
            "pause_factor": max(0.8, min(1.5, pause_factor)),
        }
    
    def get_review_recommendations(self) -> list[dict]:
        """Get topics due for review."""
        now = time.time()
        due = []
        
        for record in self.state.mastery_records.values():
            if record.review_due > 0 and record.review_due <= now:
                due.append({
                    "subtopic_id": record.subtopic_id,
                    "mastery": record.mastery,
                    "days_overdue": (now - record.review_due) / 86400,
                    "priority": "high" if record.mastery < 0.6 else "medium",
                })
        
        due.sort(key=lambda x: x["days_overdue"], reverse=True)
        return due[:5]  # Top 5
    
    def get_progress_report(self) -> dict:
        """Generate progress report."""
        total_subtopics = sum(
            len(t.subtopics) 
            for m in self.subject.modules 
            for t in m.topics
        )
        
        mastered = sum(1 for r in self.state.mastery_records.values() if r.mastery >= 0.8)
        learning = sum(1 for r in self.state.mastery_records.values() if 0.4 <= r.mastery < 0.8)
        struggling = sum(1 for r in self.state.mastery_records.values() if r.mastery < 0.4)
        
        avg_mastery = sum(r.mastery for r in self.state.mastery_records.values()) / max(1, len(self.state.mastery_records))
        
        session_time = time.time() - self.state.session_start
        
        return {
            "student_id": self.student_id,
            "session_duration_min": session_time / 60,
            "total_study_time_min": self.state.total_study_time / 60,
            "segments_completed": self.state.segments_completed,
            "questions_answered": self.state.questions_answered,
            "questions_correct": self.state.questions_correct,
            "accuracy": self.state.questions_correct / max(1, self.state.questions_answered),
            "subtopics_mastered": mastered,
            "subtopics_learning": learning,
            "subtopics_struggling": struggling,
            "average_mastery": avg_mastery,
            "completion_percent": len(self.state.mastery_records) / total_subtopics * 100,
            "current_position": {
                "module": self.state.current_module,
                "topic": self.state.current_topic,
                "subtopic": self.state.current_subtopic,
                "segment": self.state.current_segment,
            },
            "interventions_used": self.state.interventions_used,
            "review_due": len(self.get_review_recommendations()),
        }
    
    def set_mode(self, mode: LearningMode):
        """Set learning mode."""
        self.state.mode = mode
        self.save_state()
    
    def set_language(self, language: str):
        """Set teaching language."""
        self.state.language = language
        self.save_state()
    
    def handle_student_request(self, request: str) -> dict:
        """Handle student requests: explain again, example, hindi, skip, etc."""
        request = request.lower().strip()
        
        if any(w in request for w in ["again", "repeat", "dobara", "phir se"]):
            return self.apply_intervention(InterventionType.REPEAT)
        
        if any(w in request for w in ["simple", "simplify", "easier", "asaan", "simple language"]):
            return self.apply_intervention(InterventionType.SIMPLIFY)
        
        if any(w in request for w in ["example", "another example", "ek example", "example do"]):
            return self.apply_intervention(InterventionType.EXAMPLE)
        
        if any(w in request for w in ["visual", "diagram", "chart", "graph", "picture", "dikhao"]):
            return self.apply_intervention(InterventionType.VISUAL)
        
        if any(w in request for w in ["hindi", "हिंदी"]):
            self.set_language("hindi")
            return {"action": "language_changed", "language": "hindi"}
        
        if any(w in request for w in ["english"]):
            self.set_language("english")
            return {"action": "language_changed", "language": "english"}
        
        if any(w in request for w in ["hinglish", "hinglish mein"]):
            self.set_language("hinglish")
            return {"action": "language_changed", "language": "hinglish"}
        
        if any(w in request for w in ["skip", "next", "aage", "aage badho"]):
            return self.apply_intervention(InterventionType.SKIP)
        
        if any(w in request for w in ["practice", "quiz", "test", "abhyas"]):
            return self.apply_intervention(InterventionType.PRACTICE)
        
        if any(w in request for w in ["break", "rest", "pause", "break chahiye"]):
            return self.apply_intervention(InterventionType.BREAK)
        
        return {"action": "unknown", "message": "I didn't understand that request."}
    
    def register_intervention_callback(self, intervention: InterventionType, callback: Callable):
        """Register callback for intervention."""
        self.intervention_callbacks[intervention] = callback


# Global instance
ADAPTIVE_ENGINE = AdaptiveLearningEngine()