"""Natural Teaching Engine - Conversational, adaptive explanations with Hinglish support."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

from app.education.ml_knowledge_base import (
    Subject, Module, Topic, Subtopic, SpeechSegment, ContentType, Difficulty,
    get_subject, get_module, get_topic, get_subtopic, ML_SUBJECT
)


class TeachingMode(Enum):
    OVERVIEW = "overview"
    STANDARD = "standard"
    DETAILED = "detailed"
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Language(Enum):
    ENGLISH = "english"
    HINDI = "hindi"
    HINGLISH = "hinglish"


@dataclass
class TeachingContext:
    """Current teaching context and state."""
    subject_id: str = "machine-learning"
    module_id: str = "1"
    topic_id: str = "introduction-to-ml"
    subtopic_id: str = "1.1"
    segment_index: int = 0
    language: Language = Language.HINGLISH
    mode: TeachingMode = TeachingMode.STANDARD
    student_level: Difficulty = Difficulty.BEGINNER
    mastered_concepts: set = field(default_factory=set)
    weak_concepts: set = field(default_factory=set)
    session_questions_asked: int = 0
    session_correct_answers: int = 0
    interrupted: bool = False
    last_question: Optional[str] = None
    awaiting_response: bool = False


@dataclass
class TeachingResponse:
    """Response from the teaching engine."""
    speech_segments: list[SpeechSegment]
    visual_cues: list[str]
    assessment_question: Optional[dict] = None
    notes_content: Optional[str] = None
    code_example: Optional[str] = None
    math_expressions: list[str] = field(default_factory=list)
    next_action: str = "continue"  # continue, ask_question, wait, repeat, skip
    metadata: dict = field(default_factory=dict)


class NaturalTeachingEngine:
    """Generates natural, conversational teaching content from knowledge base."""
    
    def __init__(self):
        self.context = TeachingContext()
        self.subject = ML_SUBJECT
        self._segment_cache: dict[str, list[SpeechSegment]] = {}
        self._transition_phrases = self._load_transition_phrases()
        self._hinglish_connectors = self._load_hinglish_connectors()
        
    def _load_transition_phrases(self) -> dict[str, list[str]]:
        """Load natural transition phrases for different contexts."""
        return {
            "intro": [
                "Okay, aaj hum {topic} samjhenge.",
                "Chalo {topic} shuru karte hain.",
                "Ab hum {topic} pe aate hain.",
            ],
            "continue": [
                "Ab agla concept.",
                "Chalo aage badhte hain.",
                "Next important cheez.",
            ],
            "example": [
                "Ek example se samjhate hain.",
                "Practical example lete hain.",
                "Real life mein aisa hota hai.",
            ],
            "formula": [
                "Iske liye formula ye hai.",
                "Mathematically ye aise likhte hain.",
                "Equation kuch aisi hoti hai.",
            ],
            "code": [
                "Ab code mein kaise likhenge.",
                "Python implementation dekho.",
                "Code kuch aisa hoga.",
            ],
            "summary": [
                "Toh summary ye hai ki...",
                "Main points ye the.",
                "Yaad rakhne wali baat ye hai.",
            ],
            "question": [
                "Quick question.",
                "Ek sawal puchta hoon.",
                "Check karte hain samajh aaya ki nahi.",
            ],
            "misconception": [
                "Ek common confusion clear kar deta hoon.",
                "Bahut log yahan mistake karte hain.",
                "Important distinction ye hai.",
            ],
            "encouragement": [
                "Sahi ja rahe ho.",
                "Good, samajh aa raha hai.",
                "Badhiya, continue karte hain.",
            ],
        }
    
    def _load_hinglish_connectors(self) -> dict[str, list[str]]:
        """Load natural Hinglish connectors and fillers."""
        return {
            "start": ["Okay,", "So,", "Chalo,", "Ab,", "Dekho,"],
            "transition": ["Phir,", "Uske baad,", "Aur ek cheez,", "Important point,"],
            "explanation": ["Matlab ye ki,", "Easy words mein,", "Simple bola toh,"],
            "emphasis": ["Ye bahut important hai,", "Dhyaan se suno,", "Ye samajh lo,"],
            "question": ["Samjha?", "Clear hai?", "Koi doubt?", "Theek?"],
            "pause": ["...", "Hmm,", "Thoda rukte hain,"],
        }
    
    def set_context(self, subject_id: str = None, module_id: str = None, 
                    topic_id: str = None, subtopic_id: str = None,
                    language: Language = None, mode: TeachingMode = None,
                    student_level: Difficulty = None):
        """Update teaching context."""
        if subject_id:
            self.context.subject_id = subject_id
            self.subject = get_subject(subject_id) or ML_SUBJECT
        if module_id:
            self.context.module_id = module_id
        if topic_id:
            self.context.topic_id = topic_id
        if subtopic_id:
            self.context.subtopic_id = subtopic_id
        if language:
            self.context.language = language
        if mode:
            self.context.mode = mode
        if student_level:
            self.context.student_level = student_level
        self.context.segment_index = 0
    
    def get_current_subtopic(self) -> Optional[Subtopic]:
        """Get the current subtopic from context."""
        module = get_module(self.subject, self.context.module_id)
        if not module:
            return None
        topic = get_topic(module, self.context.topic_id)
        if not topic:
            return None
        return get_subtopic(topic, self.context.subtopic_id)
    
    def generate_teaching_response(self, user_input: str = "") -> TeachingResponse:
        """Generate natural teaching response for current context."""
        subtopic = self.get_current_subtopic()
        if not subtopic:
            return TeachingResponse(
                speech_segments=[],
                visual_cues=[],
                next_action="error",
                metadata={"error": "Subtopic not found"}
            )
        
        # Handle user input if awaiting response
        if self.context.awaiting_response and user_input:
            return self._handle_student_response(user_input, subtopic)
        
        # Generate segments for current subtopic
        segments = self._get_adapted_segments(subtopic)
        
        # Get current segment
        if self.context.segment_index >= len(segments):
            # Move to next subtopic or finish
            return self._advance_to_next(subtopic)
        
        current_segment = segments[self.context.segment_index]
        
        # Build response
        response = self._build_segment_response(current_segment, subtopic)
        
        # Add transition if not first segment
        if self.context.segment_index > 0:
            response.speech_segments.insert(0, self._create_transition_segment(subtopic))
        
        return response
    
    def _get_adapted_segments(self, subtopic: Subtopic) -> list[SpeechSegment]:
        """Get segments adapted for current mode, language, and student level."""
        cache_key = f"{subtopic.id}_{self.context.mode.value}_{self.context.language.value}_{self.context.student_level.value}"
        
        if cache_key in self._segment_cache:
            return self._segment_cache[cache_key]
        
        segments = list(subtopic.teaching_segments)
        
        # Filter by difficulty
        if self.context.mode == TeachingMode.OVERVIEW:
            segments = [s for s in segments if s.difficulty == Difficulty.BEGINNER]
        elif self.context.mode == TeachingMode.BEGINNER:
            segments = [s for s in segments if s.difficulty in (Difficulty.BEGINNER, Difficulty.INTERMEDIATE)]
        elif self.context.student_level == Difficulty.ADVANCED:
            # Include all but can speed up
            pass
        
        # Adapt language
        if self.context.language != Language.HINGLISH:
            segments = [self._translate_segment(s, self.context.language) for s in segments]
        
        # Adapt speed based on mode and difficulty
        for seg in segments:
            seg = self._adapt_segment_speed(seg)
        
        self._segment_cache[cache_key] = segments
        return segments
    
    def _translate_segment(self, segment: SpeechSegment, target_language: Language) -> SpeechSegment:
        """Translate segment to target language (simplified)."""
        # In production, this would use proper translation
        # For now, return original with language marker
        return SpeechSegment(
            type=segment.type,
            content=f"[{target_language.value}] {segment.content}",
            language=target_language.value,
            difficulty=segment.difficulty,
            duration_estimate_sec=segment.duration_estimate_sec,
            pause_after_ms=segment.pause_after_ms,
            speed_wpm=segment.speed_wpm,
            interruptible=segment.interruptible,
            visual_cue=segment.visual_cue,
            math_expressions=segment.math_expressions,
        )
    
    def _adapt_segment_speed(self, segment: SpeechSegment) -> SpeechSegment:
        """Adapt speaking speed based on context."""
        speed = segment.speed_wpm
        
        if self.context.mode == TeachingMode.OVERVIEW:
            speed = int(speed * 1.2)
        elif self.context.mode == TeachingMode.DETAILED:
            speed = int(speed * 0.9)
        
        if segment.difficulty == Difficulty.ADVANCED:
            speed = int(speed * 0.85)
        elif segment.type == ContentType.FORMULA:
            speed = int(speed * 0.8)
        elif segment.type == ContentType.CODE:
            speed = int(speed * 0.75)
        
        return SpeechSegment(
            type=segment.type,
            content=segment.content,
            language=segment.language,
            difficulty=segment.difficulty,
            duration_estimate_sec=segment.duration_estimate_sec,
            pause_after_ms=segment.pause_after_ms,
            speed_wpm=max(90, min(180, speed)),
            interruptible=segment.interruptible,
            visual_cue=segment.visual_cue,
            math_expressions=segment.math_expressions,
        )
    
    def _create_transition_segment(self, subtopic: Subtopic) -> SpeechSegment:
        """Create a natural transition segment."""
        transitions = self._transition_phrases.get("continue", ["Agla concept."])
        phrase = random.choice(transitions)
        
        connectors = self._hinglish_connectors["transition"]
        connector = random.choice(connectors)
        
        return SpeechSegment(
            type=ContentType.EXPLANATION,
            content=f"{connector} {phrase}",
            language=self.context.language.value,
            difficulty=Difficulty.BEGINNER,
            duration_estimate_sec=2.0,
            pause_after_ms=400,
            speed_wpm=140,
            interruptible=True,
        )
    
    def _build_segment_response(self, segment: SpeechSegment, subtopic: Subtopic) -> TeachingResponse:
        """Build complete response for a segment."""
        visual_cues = []
        if segment.visual_cue:
            visual_cues.append(segment.visual_cue)
        visual_cues.extend(subtopic.visual_specs)
        
        notes_content = None
        if segment.type in (ContentType.DEFINITION, ContentType.EXPLANATION, ContentType.FORMULA):
            notes_content = self._generate_notes_for_segment(segment, subtopic)
        
        code_example = None
        if segment.type == ContentType.CODE and subtopic.code_examples:
            code_example = subtopic.code_examples[0]
        
        assessment_question = None
        if segment.type == ContentType.ASSESSMENT and subtopic.assessment_questions:
            assessment_question = subtopic.assessment_questions[0]
            self.context.awaiting_response = True
            self.context.last_question = assessment_question.get("question", "")
        
        next_action = "continue"
        if segment.type == ContentType.ASSESSMENT:
            next_action = "ask_question"
        elif self.context.segment_index == len(self._get_adapted_segments(subtopic)) - 1:
            next_action = "advance"
        
        return TeachingResponse(
            speech_segments=[segment],
            visual_cues=list(set(visual_cues)),
            assessment_question=assessment_question,
            notes_content=notes_content,
            code_example=code_example,
            math_expressions=list(segment.math_expressions),
            next_action=next_action,
            metadata={
                "subtopic_id": subtopic.id,
                "segment_index": self.context.segment_index,
                "total_segments": len(self._get_adapted_segments(subtopic)),
            }
        )
    
    def _generate_notes_for_segment(self, segment: SpeechSegment, subtopic: Subtopic) -> str:
        """Generate structured notes for a segment."""
        notes_parts = []
        
        if segment.type == ContentType.DEFINITION:
            notes_parts.append(f"**Definition:** {subtopic.definition}")
        elif segment.type == ContentType.FORMULA and subtopic.formulas:
            notes_parts.append("**Formulas:**")
            for f in subtopic.formulas:
                notes_parts.append(f"  - {f}")
        elif segment.type == ContentType.EXPLANATION:
            notes_parts.append(f"**Key Point:** {segment.content}")
        
        if subtopic.misconceptions:
            notes_parts.append("**Common Misconceptions:**")
            for m in subtopic.misconceptions[:3]:
                notes_parts.append(f"  - ❌ {m}")
        
        return "\n".join(notes_parts)
    
    def _handle_student_response(self, user_input: str, subtopic: Subtopic) -> TeachingResponse:
        """Handle student's response to assessment question."""
        self.context.awaiting_response = False
        self.context.session_questions_asked += 1
        
        # Simple evaluation (in production, use semantic evaluation)
        is_correct = self._evaluate_response(user_input, subtopic)
        
        if is_correct:
            self.context.session_correct_answers += 1
            self.context.mastered_concepts.add(subtopic.id)
            feedback = self._generate_positive_feedback()
        else:
            self.context.weak_concepts.add(subtopic.id)
            feedback = self._generate_corrective_feedback(subtopic, user_input)
        
        # Move to next segment
        self.context.segment_index += 1
        
        return TeachingResponse(
            speech_segments=[SpeechSegment(
                type=ContentType.EXPLANATION,
                content=feedback,
                language=self.context.language.value,
                difficulty=Difficulty.BEGINNER,
                duration_estimate_sec=5.0,
                pause_after_ms=600,
                speed_wpm=130,
            )],
            visual_cues=[],
            next_action="continue",
            metadata={"evaluation": "correct" if is_correct else "incorrect"}
        )
    
    def _evaluate_response(self, user_input: str, subtopic: Subtopic) -> bool:
        """Simple response evaluation (placeholder for semantic evaluation)."""
        if not subtopic.assessment_questions:
            return True
        
        expected = subtopic.assessment_questions[0].get("expected_answer", "").lower()
        user_lower = user_input.lower()
        
        # Check for key terms
        key_terms = expected.split()
        matches = sum(1 for term in key_terms if term in user_lower)
        
        return matches >= len(key_terms) * 0.5
    
    def _generate_positive_feedback(self) -> str:
        """Generate encouraging feedback for correct answer."""
        phrases = [
            "Sahi jawab! Bahut badhiya.",
            "Bilkul sahi. Samajh aa gaya.",
            "Correct! Aage badhte hain.",
            "Theek pakda. Well done!",
        ]
        return random.choice(phrases)
    
    def _generate_corrective_feedback(self, subtopic: Subtopic, user_input: str) -> str:
        """Generate constructive feedback for incorrect answer."""
        expected = subtopic.assessment_questions[0].get("expected_answer", "")
        explanation = subtopic.assessment_questions[0].get("explanation", subtopic.definition)
        
        feedback = (
            f"Nahi, thoda galat. Sahi jawab ye hota: {expected}. "
            f"{explanation} "
            f"Koi baat nahi, dobara try karte hain."
        )
        return feedback
    
    def _advance_to_next(self, current_subtopic: Subtopic) -> TeachingResponse:
        """Advance to next subtopic or topic."""
        module = get_module(self.subject, self.context.module_id)
        if not module:
            return self._create_completion_response()
        
        topic = get_topic(module, self.context.topic_id)
        if not topic:
            return self._create_completion_response()
        
        # Find next subtopic
        subtopic_ids = [s.id for s in topic.subtopics]
        current_idx = subtopic_ids.index(current_subtopic.id) if current_subtopic.id in subtopic_ids else -1
        
        if current_idx + 1 < len(subtopic_ids):
            # Next subtopic in same topic
            self.context.subtopic_id = subtopic_ids[current_idx + 1]
            self.context.segment_index = 0
            return self.generate_teaching_response()
        else:
            # Next topic
            topic_ids = [t.id for t in module.topics]
            current_topic_idx = topic_ids.index(self.context.topic_id) if self.context.topic_id in topic_ids else -1
            
            if current_topic_idx + 1 < len(topic_ids):
                self.context.topic_id = topic_ids[current_topic_idx + 1]
                next_topic = module.topics[current_topic_idx + 1]
                self.context.subtopic_id = next_topic.subtopics[0].id
                self.context.segment_index = 0
                return self.generate_teaching_response()
            else:
                # Next module
                return self._advance_module(module)
    
    def _advance_module(self, current_module: Module) -> TeachingResponse:
        """Advance to next module."""
        module_ids = [m.id for m in self.subject.modules]
        current_idx = module_ids.index(self.context.module_id) if self.context.module_id in module_ids else -1
        
        if current_idx + 1 < len(module_ids):
            self.context.module_id = module_ids[current_idx + 1]
            next_module = self.subject.modules[current_idx + 1]
            self.context.topic_id = next_module.topics[0].id
            self.context.subtopic_id = next_module.topics[0].subtopics[0].id
            self.context.segment_index = 0
            return self.generate_teaching_response()
        else:
            return self._create_completion_response()
    
    def _create_completion_response(self) -> TeachingResponse:
        """Create completion response."""
        accuracy = 0
        if self.context.session_questions_asked > 0:
            accuracy = self.context.session_correct_answers / self.context.session_questions_asked
        
        summary = (
            f"Module complete! Tumne {self.context.session_questions_asked} sawalon mein se "
            f"{self.context.session_correct_answers} sahi kiye. Accuracy: {accuracy:.0%}. "
            f"Mastered concepts: {len(self.context.mastered_concepts)}. "
            f"Review needed: {len(self.context.weak_concepts)}."
        )
        
        return TeachingResponse(
            speech_segments=[SpeechSegment(
                type=ContentType.EXPLANATION,
                content=summary,
                language=self.context.language.value,
                difficulty=Difficulty.BEGINNER,
                duration_estimate_sec=8.0,
                pause_after_ms=1000,
                speed_wpm=120,
            )],
            visual_cues=["completion_summary"],
            next_action="complete",
            metadata={
                "session_summary": {
                    "questions": self.context.session_questions_asked,
                    "correct": self.context.session_correct_answers,
                    "accuracy": accuracy,
                    "mastered": list(self.context.mastered_concepts),
                    "weak": list(self.context.weak_concepts),
                }
            }
        )
    
    def handle_interrupt(self, interrupt_type: str) -> TeachingResponse:
        """Handle interruptions: repeat, simplify, example, skip, language_change."""
        subtopic = self.get_current_subtopic()
        if not subtopic:
            return TeachingResponse([], [], next_action="error")
        
        if interrupt_type == "repeat":
            # Repeat current segment
            segments = self._get_adapted_segments(subtopic)
            if self.context.segment_index < len(segments):
                return self._build_segment_response(segments[self.context.segment_index], subtopic)
        
        elif interrupt_type == "simplify":
            # Provide simpler explanation
            return TeachingResponse(
                speech_segments=[SpeechSegment(
                    type=ContentType.EXPLANATION,
                    content=self._simplify_explanation(subtopic),
                    language=self.context.language.value,
                    difficulty=Difficulty.BEGINNER,
                    duration_estimate_sec=8.0,
                    pause_after_ms=600,
                    speed_wpm=110,
                )],
                visual_cues=[],
                next_action="continue",
            )
        
        elif interrupt_type == "example":
            # Provide another example
            return TeachingResponse(
                speech_segments=[SpeechSegment(
                    type=ContentType.WORKED_EXAMPLE,
                    content=self._generate_another_example(subtopic),
                    language=self.context.language.value,
                    difficulty=Difficulty.BEGINNER,
                    duration_estimate_sec=10.0,
                    pause_after_ms=600,
                    speed_wpm=120,
                )],
                visual_cues=["additional_example"],
                next_action="continue",
            )
        
        elif interrupt_type == "skip":
            # Skip to next segment
            self.context.segment_index += 1
            return self.generate_teaching_response()
        
        elif interrupt_type == "hindi":
            self.context.language = Language.HINDI
            self._segment_cache.clear()
            return self.generate_teaching_response()
        
        elif interrupt_type == "english":
            self.context.language = Language.ENGLISH
            self._segment_cache.clear()
            return self.generate_teaching_response()
        
        elif interrupt_type == "hinglish":
            self.context.language = Language.HINGLISH
            self._segment_cache.clear()
            return self.generate_teaching_response()
        
        return TeachingResponse([], [], next_action="continue")
    
    def _simplify_explanation(self, subtopic: Subtopic) -> str:
        """Generate a simpler explanation."""
        simple_templates = [
            "Easy words mein: {definition}",
            "Simple example: {example}",
            "Ek line mein: {definition}",
        ]
        template = random.choice(simple_templates)
        return template.format(
            definition=subtopic.definition[:200],
            example=subtopic.teaching_segments[0].content[:200] if subtopic.teaching_segments else "",
        )
    
    def _generate_another_example(self, subtopic: Subtopic) -> str:
        """Generate another example for the subtopic."""
        examples = {
            "1.1": "Jaise email spam filter - hum usko bahut saare emails dikhate hain 'spam' ya 'not spam' label ke saath. Uske baad naya email aata hai toh model predict karta hai.",
            "1.4": "Ek aur example: house price prediction. Square feet feature hai, price label. 1000 sqft = 50L, 2000 sqft = 80L. Model line fit karta hai.",
            "1.5": "Code example: from sklearn.tree import DecisionTreeClassifier. model = DecisionTreeClassifier(). model.fit(X_train, y_train). prediction = model.predict(X_test).",
        }
        return examples.get(subtopic.id, "Ek aur example soch raha hoon... " + subtopic.definition)


# Global instance
TEACHING_ENGINE = NaturalTeachingEngine()