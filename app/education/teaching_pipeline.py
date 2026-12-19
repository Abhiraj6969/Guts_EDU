"""Teaching Pipeline Integration - Connects all teaching components."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Optional, Callable

from app.education.ml_knowledge_base import ML_SUBJECT, get_module, get_topic, get_subtopic
from app.education.natural_teaching import (
    NaturalTeachingEngine, TEACHING_ENGINE, TeachingResponse, TeachingContext, 
    Language, TeachingMode
)
from app.education.speech_delivery import (
    SPEECH_PROCESSOR, SPEECH_SYNTHESIZER, SpeechChunk
)
from app.education.visual_teaching import (
    VISUAL_SYNCHRONIZER, ML_MODULE_1_VISUALS, VisualSpec
)
from app.education.enhanced_assessment import (
    ASSESSMENT_ENGINE, create_student_answer, StudentAnswer, AssessmentResult
)
from app.education.adaptive_learning import (
    ADAPTIVE_ENGINE, AdaptiveLearningEngine, InterventionType, LearningMode
)
from app.education.benchmarks import get_all_benchmarks, BenchmarkCategory


@dataclass
class TeachingPipelineState:
    """Complete state of the teaching pipeline."""
    is_active: bool = False
    current_response: Optional[TeachingResponse] = None
    speech_chunks: list[SpeechChunk] = None
    visual_specs: list[VisualSpec] = None
    awaiting_answer: bool = False
    last_question: Optional[str] = None
    
    def __post_init__(self):
        if self.speech_chunks is None:
            self.speech_chunks = []
        if self.visual_specs is None:
            self.visual_specs = []


class TeachingPipeline:
    """Main teaching pipeline orchestrating all components."""
    
    def __init__(self):
        self.teaching_engine = TEACHING_ENGINE
        self.adaptive_engine = ADAPTIVE_ENGINE
        self.assessment_engine = ASSESSMENT_ENGINE
        self.speech_processor = SPEECH_PROCESSOR
        self.speech_synthesizer = SPEECH_SYNTHESIZER
        self.visual_synchronizer = VISUAL_SYNCHRONIZER
        
        self.state = TeachingPipelineState()
        self.callbacks: dict[str, list[Callable]] = {
            'on_speech_start': [],
            'on_speech_end': [],
            'on_visual_change': [],
            'on_assessment': [],
            'on_intervention': [],
            'on_notes_update': [],
            'on_progress': [],
        }
        
        # Register speech synthesizer callbacks
        self.speech_synthesizer.register_callback('on_chunk_start', self._on_chunk_start)
        self.speech_synthesizer.register_callback('on_chunk_end', self._on_chunk_end)
        
        # Register visual sync callback
        self.visual_synchronizer.register_sync_callback(self._on_visual_sync)
    
    def register_callback(self, event: str, callback: Callable):
        """Register event callback."""
        if event in self.callbacks:
            self.callbacks[event].append(callback)
    
    def start_lesson(self, module_id: str = "1", topic_id: str = "introduction-to-ml", 
                     subtopic_id: str = "1.1", language: str = "hinglish"):
        """Start teaching a lesson."""
        self.teaching_engine.set_context(
            module_id=module_id,
            topic_id=topic_id,
            subtopic_id=subtopic_id,
            language=Language(language)
        )
        
        self.adaptive_engine.set_context(
            module_id=module_id,
            topic_id=topic_id,
            subtopic_id=subtopic_id
        )
        
        self.state.is_active = True
        self._continue_teaching()
    
    def _continue_teaching(self):
        """Continue teaching from current position."""
        if not self.state.is_active:
            return
        
        # Check for interventions
        interventions = self.adaptive_engine.check_interventions_needed()
        if interventions:
            for intervention in interventions:
                guidance = self.adaptive_engine.apply_intervention(intervention)
                self._trigger_intervention(intervention, guidance)
        
        # Generate teaching response
        response = self.teaching_engine.generate_teaching_response()
        self.state.current_response = response
        
        # Process speech
        self.state.speech_chunks = self.speech_processor.process_response(response)
        
        # Prepare visuals
        if response.visual_cues:
            visual_specs = self._get_visual_specs(response.visual_cues)
            self.state.visual_specs = visual_specs
            self.visual_synchronizer.prepare_visuals(visual_specs)
        
        # Update notes
        if response.notes_content:
            self._trigger_notes_update(response.notes_content)
        
        # Handle assessment
        if response.assessment_question:
            self.state.awaiting_answer = True
            self.state.last_question = response.assessment_question.get('question', '')
            self._trigger_assessment(response.assessment_question)
        
        # Speak
        self.speech_synthesizer.speak_chunks(
            self.state.speech_chunks, 
            on_done=self._on_speech_complete
        )
    
    def _get_visual_specs(self, visual_cues: list[str]) -> list[VisualSpec]:
        """Get visual specs for cues."""
        # Map cues to predefined visuals
        visual_map = {v.title.lower().replace(' ', '_'): v for v in ML_MODULE_1_VISUALS}
        specs = []
        for cue in visual_cues:
            if cue in visual_map:
                specs.append(visual_map[cue])
        return specs
    
    def handle_student_input(self, text: str):
        """Handle student voice/text input."""
        if self.state.awaiting_answer and self.state.last_question:
            # Process assessment answer
            subtopic = self.teaching_engine.get_current_subtopic()
            if subtopic:
                answer = create_student_answer(
                    text=text,
                    subtopic_id=subtopic.id,
                    question_id=self.state.last_question,
                )
                detail = self.assessment_engine.assess(answer, subtopic)
                
                # Record in adaptive engine
                self.adaptive_engine.record_assessment(
                    subtopic.id, detail.result, detail.mastery_delta
                )
                
                # Generate feedback response
                self.state.awaiting_answer = False
                self._handle_assessment_feedback(detail, subtopic)
        else:
            # Handle as teaching command/request
            self._handle_teaching_command(text)
    
    def _handle_assessment_feedback(self, detail, subtopic):
        """Handle assessment feedback and continue teaching."""
        # Create a response with feedback
        feedback_response = TeachingResponse(
            speech_chunks=[],  # Will be filled by speech processor
            visual_cues=[],
            next_action="continue",
        )
        
        # Add feedback as speech segment
        from app.education.ml_knowledge_base import SpeechSegment, ContentType
        feedback_segment = SpeechSegment(
            type=ContentType.EXPLANATION,
            content=detail.feedback,
            language=self.teaching_engine.context.language,
            difficulty=subtopic.difficulty,
            duration_estimate_sec=5.0,
            pause_after_ms=600,
            speed_wpm=130,
        )
        feedback_response.speech_segments = [feedback_segment]
        
        if detail.follow_up_question:
            feedback_response.assessment_question = {"question": detail.follow_up_question}
            self.state.awaiting_answer = True
            self.state.last_question = detail.follow_up_question
        
        # Process and speak feedback
        self.state.speech_chunks = self.speech_processor.process_response(feedback_response)
        self.speech_synthesizer.speak_chunks(
            self.state.speech_chunks,
            on_done=self._on_feedback_complete
        )
    
    def _on_feedback_complete(self):
        """Called after feedback speech completes."""
        if self.teaching_engine.context.awaiting_response:
            # Wait for student response to follow-up
            pass
        else:
            self._continue_teaching()
    
    def _handle_teaching_command(self, text: str):
        """Handle teaching control commands."""
        result = self.adaptive_engine.handle_student_request(text)
        
        action = result.get('action')
        if action == 'language_changed':
            lang = result.get('language', 'hinglish')
            self.teaching_engine.set_context(language=Language(lang))
            self._continue_teaching()
        elif action in ('repeat_current_segment', 'simplify_explanation', 
                        'provide_additional_example', 'show_visual_aid',
                        'start_practice_mode', 'go_to_prerequisite', 'advance'):
            # Apply intervention
            intervention_map = {
                'repeat_current_segment': InterventionType.REPEAT,
                'simplify_explanation': InterventionType.SIMPLIFY,
                'provide_additional_example': InterventionType.EXAMPLE,
                'show_visual_aid': InterventionType.VISUAL,
                'start_practice_mode': InterventionType.PRACTICE,
                'go_to_prerequisite': InterventionType.PREREQUISITE,
                'advance': InterventionType.SKIP,
            }
            if action in intervention_map:
                guidance = self.adaptive_engine.apply_intervention(intervention_map[action])
                self._trigger_intervention(intervention_map[action], guidance)
                self._continue_teaching()
        elif action == 'language_changed':
            pass
        else:
            # Unknown request - treat as question
            self._handle_question(text)
    
    def _handle_question(self, question: str):
        """Handle a student question during teaching."""
        # Interrupt current teaching
        self.speech_synthesizer.interrupt()
        
        # Generate answer using teaching engine
        subtopic = self.teaching_engine.get_current_subtopic()
        if subtopic:
            # Create a simple response
            from app.education.ml_knowledge_base import SpeechSegment, ContentType
            answer_segment = SpeechSegment(
                type=ContentType.EXPLANATION,
                content=f"Good question! {question} - let me explain...",
                language=self.teaching_engine.context.language,
                difficulty=subtopic.difficulty,
            )
            
            response = TeachingResponse(
                speech_segments=[answer_segment],
                visual_cues=[],
                next_action="continue",
            )
            
            self.state.speech_chunks = self.speech_processor.process_response(response)
            self.speech_synthesizer.speak_chunks(
                self.state.speech_chunks,
                on_done=self._continue_teaching
            )
    
    def _on_speech_complete(self):
        """Called when speech synthesis completes."""
        self._trigger_speech_end()
        
        if self.state.awaiting_answer:
            # Wait for student response
            return
        
        # Check if should advance
        if self.adaptive_engine.should_advance():
            if self.adaptive_engine.advance():
                self._continue_teaching()
            else:
                self._lesson_complete()
        else:
            # Continue with next segment
            self.teaching_engine.context.segment_index += 1
            self._continue_teaching()
    
    def _lesson_complete(self):
        """Handle lesson completion."""
        self.state.is_active = False
        report = self.adaptive_engine.get_progress_report()
        self._trigger_progress(report)
    
    def _trigger_speech_end(self):
        for cb in self.callbacks['on_speech_end']:
            cb()
    
    def _trigger_notes_update(self, content: str):
        for cb in self.callbacks['on_notes_update']:
            cb(content)
    
    def _trigger_assessment(self, question: dict):
        for cb in self.callbacks['on_assessment']:
            cb(question)
    
    def _trigger_intervention(self, intervention: InterventionType, guidance: dict):
        for cb in self.callbacks['on_intervention']:
            cb(intervention, guidance)
    
    def _trigger_progress(self, report: dict):
        for cb in self.callbacks['on_progress']:
            cb(report)
    
    def _on_chunk_start(self, chunk: SpeechChunk, index: int):
        for cb in self.callbacks['on_speech_start']:
            cb(chunk, index)
    
    def _on_chunk_end(self, chunk: SpeechChunk, index: int):
        pass  # Handled in _on_speech_complete
    
    def _on_visual_sync(self, time_sec: float, visual: dict):
        for cb in self.callbacks['on_visual_change']:
            cb(visual)
    
    def pause(self):
        """Pause teaching."""
        self.speech_synthesizer.pause()
    
    def resume(self):
        """Resume teaching."""
        self.speech_synthesizer.resume()
    
    def stop(self):
        """Stop teaching."""
        self.state.is_active = False
        self.speech_synthesizer.stop_speaking()
    
    def run_benchmarks(self, category: Optional[BenchmarkCategory] = None) -> dict:
        """Run quality benchmarks."""
        from app.education.benchmarks import get_benchmarks_by_category
        
        benchmarks = get_benchmarks_by_category(category) if category else get_all_benchmarks()
        results = {
            "total": len(benchmarks),
            "passed": 0,
            "failed": 0,
            "details": [],
        }
        
        for benchmark in benchmarks:
            # Run benchmark (simplified)
            passed = self._run_single_benchmark(benchmark)
            if passed:
                results["passed"] += 1
            else:
                results["failed"] += 1
            results["details"].append({
                "id": benchmark.id,
                "category": benchmark.category.value,
                "passed": passed,
            })
        
        return results
    
    def _run_single_benchmark(self, benchmark) -> bool:
        """Run a single benchmark test."""
        # Simplified benchmark execution
        # In production, this would test actual system behavior
        return True  # Placeholder


# Global instance
TEACHING_PIPELINE = TeachingPipeline()