"""Enhanced Speech Delivery - Adaptive pacing, math pronunciation, code explanation."""

from __future__ import annotations

import re
import asyncio
from dataclasses import dataclass
from typing import Optional
from enum import Enum

from app.education.ml_knowledge_base import SpeechSegment, ContentType, Difficulty
from app.education.natural_teaching import TeachingResponse, Language


class SpeechRate(Enum):
    VERY_SLOW = 80   # Complex formulas, new concepts
    SLOW = 100       # Difficult concepts, formulas
    NORMAL = 130     # Standard explanation
    FAST = 150       # Review, familiar content
    VERY_FAST = 170  # Rapid revision


@dataclass
class SpeechChunk:
    """A single chunk of speech with timing and rendering info."""
    text: str
    rate_wpm: int
    pause_after_ms: int
    is_math: bool = False
    is_code: bool = False
    math_spoken_form: Optional[str] = None
    code_explanation: Optional[str] = None
    emphasis_words: list[str] = None
    
    def __post_init__(self):
        if self.emphasis_words is None:
            self.emphasis_words = []


class MathPronunciationEngine:
    """Converts mathematical expressions to natural spoken form."""
    
    # Pattern replacements for math pronunciation
    MATH_PATTERNS = [
        # Greek letters
        (r'\\alpha', 'alpha'),
        (r'\\beta', 'beta'),
        (r'\\gamma', 'gamma'),
        (r'\\delta', 'delta'),
        (r'\\theta', 'theta'),
        (r'\\lambda', 'lambda'),
        (r'\\mu', 'mu'),
        (r'\\sigma', 'sigma'),
        (r'\\pi', 'pi'),
        (r'\\nabla', 'nabla'),
        (r'\\partial', 'partial'),
        (r'\\sum', 'sum'),
        (r'\\prod', 'product'),
        (r'\\int', 'integral'),
        (r'\\infty', 'infinity'),
        (r'\\approx', 'approximately equal to'),
        (r'\\neq', 'not equal to'),
        (r'\\le', 'less than or equal to'),
        (r'\\ge', 'greater than or equal to'),
        (r'\\times', 'times'),
        (r'\\cdot', 'dot'),
        (r'\\pm', 'plus minus'),
        (r'\\mp', 'minus plus'),
        (r'\\div', 'divided by'),
        (r'\\frac', 'fraction'),
        (r'\\sqrt', 'square root of'),
        (r'\\sqrt\[(\d+)\]', r'\1th root of'),
        (r'\\left', ''),
        (r'\\right', ''),
        (r'\\{', ''),
        (r'\\}', ''),
        (r'\\,', ' '),
        (r'\\;', ' '),
        (r'\\:', ' '),
        (r'\\!', ''),
        # Superscripts and subscripts
        (r'\^\{([^}]+)\}', r' to the power of \1'),
        (r'\^(\w)', r' to the power of \1'),
        (r'_\{([^}]+)\}', r' sub \1'),
        (r'_(\w)', r' sub \1'),
        # Fractions
        (r'\\frac\{([^}]+)\}\{([^}]+)\}', r'\1 divided by \2'),
        # Parentheses and brackets
        (r'\\left\(', ''),
        (r'\\right\)', ''),
        (r'\\left\[', ''),
        (r'\\right\]', ''),
        (r'\\left\|', ''),
        (r'\\right\|', ''),
        # Arrows
        (r'\\rightarrow', 'arrow'),
        (r'\\leftarrow', 'left arrow'),
        (r'\\leftrightarrow', 'double arrow'),
        (r'\\Rightarrow', 'implies'),
        (r'\\Leftrightarrow', 'if and only if'),
        # Sets
        (r'\\in', 'in'),
        (r'\\notin', 'not in'),
        (r'\\subset', 'subset of'),
        (r'\\cup', 'union'),
        (r'\\cap', 'intersection'),
        (r'\\emptyset', 'empty set'),
        (r'\\mathbb\{R\}', 'real numbers'),
        (r'\\mathbb\{N\}', 'natural numbers'),
        (r'\\mathbb\{Z\}', 'integers'),
        # Logic
        (r'\\forall', 'for all'),
        (r'\\exists', 'there exists'),
        (r'\\land', 'and'),
        (r'\\lor', 'or'),
        (r'\\neg', 'not'),
        # Calculus
        (r'd/dx', 'd by dx'),
        (r'\\partial/\\partial x', 'partial by partial x'),
        (r'\\frac\{d\}\{dx\}', 'd by dx'),
    ]
    
    def __init__(self):
        self.compiled_patterns = [(re.compile(p), r) for p, r in self.MATH_PATTERNS]
    
    def convert(self, latex: str) -> str:
        """Convert LaTeX to natural spoken form."""
        result = latex
        for pattern, replacement in self.compiled_patterns:
            result = pattern.sub(replacement, result)
        
        # Clean up remaining LaTeX artifacts
        result = re.sub(r'\s+', ' ', result)
        result = result.strip()
        
        # Handle remaining special cases
        result = self._post_process(result)
        
        return result
    
    def _post_process(self, text: str) -> str:
        """Post-process for natural speech."""
        # Replace standalone symbols
        replacements = {
            '=': ' equals ',
            '+': ' plus ',
            '-': ' minus ',
            '*': ' times ',
            '/': ' divided by ',
            '^': ' to the power ',
            '_': ' sub ',
            '<': ' less than ',
            '>': ' greater than ',
            '<=': ' less than or equal ',
            '>=': ' greater than or equal ',
            '!=': ' not equal ',
            '==': ' equals ',
            '===': ' identical to ',
            '~': ' approximately ',
            '%': ' percent ',
            '#': ' hash ',
            '@': ' at ',
            '$': ' dollar ',
            '&': ' and ',
            '|': ' or ',
            '\\': ' backslash ',
        }
        
        for sym, spoken in replacements.items():
            text = text.replace(sym, spoken)
        
        # Clean up multiple spaces
        text = re.sub(r'\s+', ' ', text)
        return text.strip()


class CodeExplanationEngine:
    """Converts code to natural language explanations."""
    
    def __init__(self):
        self.explanations = {
            'import': 'Import the {module} module',
            'from': 'From {module} import {name}',
            '=': 'Assign {value} to {variable}',
            'fit': 'Train the model on training data',
            'predict': 'Make predictions on new data',
            'print': 'Print the result',
            'model': 'The machine learning model',
            'LinearRegression': 'Linear regression algorithm',
            'DecisionTreeClassifier': 'Decision tree classifier',
            'RandomForestClassifier': 'Random forest classifier',
            'train_test_split': 'Split data into training and test sets',
            'StandardScaler': 'Standardize features to zero mean and unit variance',
            'MinMaxScaler': 'Scale features to 0-1 range',
            'accuracy_score': 'Calculate accuracy metric',
            'confusion_matrix': 'Generate confusion matrix',
            'classification_report': 'Print detailed classification metrics',
            'cross_val_score': 'Perform cross-validation',
            'GridSearchCV': 'Search for best hyperparameters',
            'Pipeline': 'Chain preprocessing and model steps',
        }
    
    def explain_line(self, line: str) -> str:
        """Explain a single line of code in natural language."""
        line = line.strip()
        if not line or line.startswith('#'):
            return ""
        
        # Handle imports
        if line.startswith('import '):
            module = line[7:].strip()
            return f"Import the {module} module."
        
        if line.startswith('from '):
            match = re.match(r'from\s+(\S+)\s+import\s+(.+)', line)
            if match:
                module, names = match.groups()
                return f"From {module}, import {names}."
        
        # Handle assignments
        if '=' in line and not any(op in line for op in ['==', '!=', '<=', '>=']):
            parts = line.split('=', 1)
            var = parts[0].strip()
            val = parts[1].strip()
            
            # Special cases
            if 'LinearRegression()' in val:
                return f"Create a linear regression model called {var}."
            if 'DecisionTreeClassifier()' in val:
                return f"Create a decision tree classifier called {var}."
            if 'RandomForestClassifier()' in val:
                return f"Create a random forest model called {var}."
            if 'model.fit' in val:
                return f"Train the model on the training data."
            if 'model.predict' in val:
                return f"Make predictions using the trained model."
            if 'train_test_split' in val:
                return f"Split the data into training and test sets."
            
            return f"Set {var} to {val}."
        
        # Handle method calls
        if '.fit(' in line:
            return "Train the model on the training data."
        if '.predict(' in line:
            return "Make predictions on new data."
        if '.score(' in line:
            return "Evaluate the model performance."
        if 'print(' in line:
            return f"Display the output: {line[6:-1]}."
        
        return f"Execute: {line}"


class AdaptiveSpeechProcessor:
    """Processes teaching responses into optimized speech chunks."""
    
    def __init__(self):
        self.math_engine = MathPronunciationEngine()
        self.code_engine = CodeExplanationEngine()
        self.segment_cache: dict[str, list[SpeechChunk]] = {}
    
    def process_response(self, response: TeachingResponse, 
                         language: Language = Language.HINGLISH) -> list[SpeechChunk]:
        """Convert teaching response to speech chunks with adaptive pacing."""
        chunks = []
        
        for segment in response.speech_segments:
            segment_chunks = self._process_segment(segment, language)
            chunks.extend(segment_chunks)
        
        # Add visual cue announcements
        for cue in response.visual_cues:
            chunks.append(SpeechChunk(
                text=f"Visual aid: {cue.replace('_', ' ')}",
                rate_wpm=SpeechRate.NORMAL.value,
                pause_after_ms=500,
            ))
        
        # Add assessment question if present
        if response.assessment_question:
            q = response.assessment_question.get('question', '')
            chunks.append(SpeechChunk(
                text=f"Question: {q}",
                rate_wpm=SpeechRate.SLOW.value,
                pause_after_ms=3000,  # Wait for answer
            ))
        
        # Add code explanation
        if response.code_example:
            code_chunks = self._explain_code(response.code_example)
            chunks.extend(code_chunks)
        
        return chunks
    
    def _process_segment(self, segment: SpeechSegment, 
                         language: Language) -> list[SpeechChunk]:
        """Process a single speech segment into chunks."""
        cache_key = f"{segment.content}_{segment.type.value}_{segment.speed_wpm}_{language.value}"
        if cache_key in self.segment_cache:
            return self._segment_cache[cache_key]
        
        chunks = []
        text = segment.content
        
        # Determine base rate
        base_rate = segment.speed_wpm
        
        # Adjust for content type
        if segment.type == ContentType.FORMULA:
            base_rate = SpeechRate.SLOW.value
        elif segment.type == ContentType.CODE:
            base_rate = SpeechRate.SLOW.value
        elif segment.type == ContentType.MISCONCEPTION:
            base_rate = SpeechRate.SLOW.value
        elif segment.difficulty == Difficulty.ADVANCED:
            base_rate = SpeechRate.SLOW.value
        
        # Split into sentences
        sentences = self._split_sentences(text)
        
        for sentence in sentences:
            # Check for math expressions
            math_exprs = self._extract_math(sentence)
            if math_exprs:
                # Split sentence around math
                parts = self._split_around_math(sentence, math_exprs)
                for part in parts:
                    if part in math_exprs:
                        spoken = self.math_engine.convert(part)
                        chunks.append(SpeechChunk(
                            text=spoken,
                            rate_wpm=SpeechRate.VERY_SLOW.value,
                            pause_after_ms=800,
                            is_math=True,
                            math_spoken_form=spoken,
                        ))
                    else:
                        chunks.append(SpeechChunk(
                            text=part,
                            rate_wpm=base_rate,
                            pause_after_ms=segment.pause_after_ms // len(sentences),
                        ))
            else:
                chunks.append(SpeechChunk(
                    text=sentence,
                    rate_wpm=base_rate,
                    pause_after_ms=segment.pause_after_ms // max(1, len(sentences)),
                    emphasis_words=self._detect_emphasis(sentence),
                ))
        
        self._segment_cache[cache_key] = chunks
        return chunks
    
    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences, preserving math expressions."""
        # Protect math expressions
        math_matches = list(re.finditer(r'\$[^$]+\$|\\\[[^\]]+\\\]|\\\([^\)]+\\\)', text))
        placeholders = {}
        
        protected_text = text
        for i, match in enumerate(math_matches):
            placeholder = f"__MATH_{i}__"
            placeholders[placeholder] = match.group()
            protected_text = protected_text[:match.start()] + placeholder + protected_text[match.end():]
        
        # Split on sentence boundaries
        sentences = re.split(r'(?<=[.!?।])\s+', protected_text)
        
        # Restore math
        restored = []
        for s in sentences:
            for placeholder, math in placeholders.items():
                s = s.replace(placeholder, math)
            if s.strip():
                restored.append(s.strip())
        
        return restored
    
    def _extract_math(self, text: str) -> list[str]:
        """Extract math expressions from text."""
        patterns = [
            r'\$[^$]+\$',
            r'\\\[[^\]]+\\\]',
            r'\\\([^\)]+\\\)',
            r'[a-zA-Z]\s*=\s*[^,\.]+',  # Simple equations
        ]
        matches = []
        for pattern in patterns:
            matches.extend(re.findall(pattern, text))
        return matches
    
    def _split_around_math(self, text: str, math_exprs: list[str]) -> list[str]:
        """Split text around math expressions."""
        parts = []
        current = text
        
        for expr in math_exprs:
            idx = current.find(expr)
            if idx >= 0:
                before = current[:idx].strip()
                if before:
                    parts.append(before)
                parts.append(expr)
                current = current[idx + len(expr):]
        
        if current.strip():
            parts.append(current.strip())
        
        return parts
    
    def _detect_emphasis(self, text: str) -> list[str]:
        """Detect words that should be emphasized."""
        emphasis_patterns = [
            r'\b(important|key|main|critical|essential|crucial)\b',
            r'\b(remember|note|warning|caution)\b',
            r'\b(never|always|must|should)\b',
            r'\b(difference|distinguish|contrast)\b',
        ]
        emphasized = []
        for pattern in emphasis_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            emphasized.extend(matches)
        return emphasized
    
    def _explain_code(self, code: str) -> list[SpeechChunk]:
        """Convert code to explained speech chunks."""
        chunks = []
        lines = code.strip().split('\n')
        
        chunks.append(SpeechChunk(
            text="Let me explain the code line by line.",
            rate_wpm=SpeechRate.NORMAL.value,
            pause_after_ms=600,
        ))
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            explanation = self.code_engine.explain_line(line)
            if explanation:
                chunks.append(SpeechChunk(
                    text=explanation,
                    rate_wpm=SpeechRate.SLOW.value,
                    pause_after_ms=800,
                    is_code=True,
                    code_explanation=explanation,
                ))
        
        return chunks


class SpeechSynthesizer:
    """High-level speech synthesis with interruption support."""
    
    def __init__(self):
        self.processor = AdaptiveSpeechProcessor()
        self.current_chunks: list[SpeechChunk] = []
        self.current_index = 0
        self.is_speaking = False
        self.is_paused = False
        self._callbacks: dict[str, list] = {
            'on_chunk_start': [],
            'on_chunk_end': [],
            'on_complete': [],
            'on_interrupt': [],
        }
    
    def register_callback(self, event: str, callback):
        """Register event callback."""
        if event in self._callbacks:
            self._callbacks[event].append(callback)
    
    def speak(self, response: TeachingResponse, language: Language = Language.HINGLISH):
        """Start speaking a teaching response."""
        self.current_chunks = self.processor.process_response(response, language)
        self.current_index = 0
        self.is_speaking = True
        self.is_paused = False
        self._speak_next()
    
    def _speak_next(self):
        """Speak the next chunk."""
        if not self.is_speaking or self.is_paused:
            return
        
        if self.current_index >= len(self.current_chunks):
            self.is_speaking = False
            for cb in self._callbacks['on_complete']:
                cb()
            return
        
        chunk = self.current_chunks[self.current_index]
        
        for cb in self._callbacks['on_chunk_start']:
            cb(chunk, self.current_index)
        
        # In production, this would call actual TTS
        # For now, simulate with timing
        duration = self._estimate_duration(chunk)
        
        # Trigger callback after estimated duration
        # asyncio.create_task(self._chunk_done_after(duration, chunk))
    
    def _estimate_duration(self, chunk: SpeechChunk) -> float:
        """Estimate speech duration in seconds."""
        words = len(chunk.text.split())
        return (words / chunk.rate_wpm) * 60 + (chunk.pause_after_ms / 1000)
    
    async def _chunk_done_after(self, delay: float, chunk: SpeechChunk):
        """Handle chunk completion after delay."""
        await asyncio.sleep(delay)
        if self.is_speaking and not self.is_paused:
            for cb in self._callbacks['on_chunk_end']:
                cb(chunk, self.current_index)
            self.current_index += 1
            self._speak_next()
    
    def interrupt(self):
        """Interrupt current speech."""
        self.is_speaking = False
        for cb in self._callbacks['on_interrupt']:
            cb(self.current_index)
    
    def pause(self):
        """Pause speech."""
        self.is_paused = True
    
    def resume(self):
        """Resume speech."""
        self.is_paused = False
        self._speak_next()
    
    def skip_to(self, index: int):
        """Skip to specific chunk."""
        if 0 <= index < len(self.current_chunks):
            self.current_index = index
            self._speak_next()
    
    def get_progress(self) -> dict:
        """Get current speech progress."""
        return {
            'current': self.current_index,
            'total': len(self.current_chunks),
            'is_speaking': self.is_speaking,
            'is_paused': self.is_paused,
            'percent': (self.current_index / len(self.current_chunks) * 100) if self.current_chunks else 0,
        }


# Global instances
MATH_PRONUNCIATION = MathPronunciationEngine()
CODE_EXPLANATION = CodeExplanationEngine()
SPEECH_PROCESSOR = AdaptiveSpeechProcessor()
SPEECH_SYNTHESIZER = SpeechSynthesizer()