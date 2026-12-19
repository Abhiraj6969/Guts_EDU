"""Allowed states for a single student turn. Each turn has its own controller."""

from enum import StrEnum


class State(StrEnum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    TRANSCRIBING = "TRANSCRIBING"
    UNDERSTANDING = "UNDERSTANDING"
    RETRIEVING = "RETRIEVING"
    REASONING = "REASONING"
    VERIFYING = "VERIFYING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"
    RECOVERING = "RECOVERING"
    ERROR = "ERROR"


NEXT = {
    State.IDLE: {State.LISTENING, State.UNDERSTANDING},
    State.LISTENING: {State.TRANSCRIBING},
    State.TRANSCRIBING: {State.UNDERSTANDING, State.IDLE},
    State.UNDERSTANDING: {State.VERIFYING, State.RETRIEVING, State.REASONING},
    State.RETRIEVING: {State.REASONING, State.VERIFYING},
    State.REASONING: {State.VERIFYING, State.RECOVERING},
    State.RECOVERING: {State.VERIFYING},
    State.VERIFYING: {State.SPEAKING, State.IDLE},
    State.SPEAKING: {State.IDLE},
    State.ERROR: {State.IDLE},
    State.INTERRUPTED: {State.IDLE},
}


class Controller:
    def __init__(self, notify):
        self.state = State.IDLE
        self.notify = notify

    def move(self, state):
        state = State(state)
        if state not in NEXT[self.state] and state not in {State.ERROR, State.INTERRUPTED}:
            raise ValueError(f"Invalid transition {self.state} to {state}")
        self.state = state
        self.notify(state)
