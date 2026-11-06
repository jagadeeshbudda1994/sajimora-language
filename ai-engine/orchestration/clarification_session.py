"""
Stateful Clarification Session Engine — Phase 0.3
Manages multi-turn conversation memory, retaining initial developer prompts,
accumulated requirement slots, and interactive questions across dialog turns.
"""

import uuid
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

@dataclass
class ConversationTurn:
    turn_index: int
    user_input: str
    clarification_question: Optional[str] = None
    extracted_slots: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

@dataclass
class ClarificationSession:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    original_prompt: str = ""
    status: str = "ACTIVE"  # "ACTIVE", "RESOLVED", "ABANDONED"
    turns: List[ConversationTurn] = field(default_factory=list)
    accumulated_requirements: Dict[str, Any] = field(default_factory=dict)
    pending_question: Optional[str] = None
    resolved_action: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def add_user_turn(self, user_input: str) -> ConversationTurn:
        """Records a new developer turn."""
        if not self.original_prompt:
            self.original_prompt = user_input

        turn = ConversationTurn(
            turn_index=len(self.turns) + 1,
            user_input=user_input
        )
        self.turns.append(turn)
        self.updated_at = time.time()
        return turn

    def set_pending_question(self, question: str):
        """Sets the active clarification question waiting for developer response."""
        self.pending_question = question
        self.status = "ACTIVE"
        self.updated_at = time.time()
        if self.turns:
            self.turns[-1].clarification_question = question

    def merge_slots(self, new_slots: Dict[str, Any]):
        """Deterministically merges newly extracted slots into accumulated state."""
        for key, value in new_slots.items():
            if value is not None and value != "" and value != {}:
                # If both are dicts, do a recursive update
                if isinstance(value, dict) and isinstance(self.accumulated_requirements.get(key), dict):
                    self.accumulated_requirements[key].update(value)
                else:
                    self.accumulated_requirements[key] = value

        self.updated_at = time.time()
        if self.turns:
            self.turns[-1].extracted_slots = self.accumulated_requirements.copy()

    def mark_resolved(self, action: str):
        """Marks the session as successfully clarified and ready for execution."""
        self.status = "RESOLVED"
        self.resolved_action = action
        self.pending_question = None
        self.updated_at = time.time()

    def get_grounded_composite_prompt(self, latest_input: Optional[str] = None) -> str:
        """
        Builds a single coherent context prompt prioritizing the developer's latest clarification
        while providing prior dialog and accumulated requirement slots as grounded context.
        """
        active_instruction = latest_input or (self.turns[-1].user_input if self.turns else self.original_prompt)
        
        if len(self.turns) <= 1 and (not latest_input or latest_input == self.original_prompt):
            return self.original_prompt

        parts = [f"Developer instruction: {active_instruction}."]
        parts.append(f"Context from prior dialog: Initial goal was '{self.original_prompt}'.")
        
        # Add intermediate clarification turns if more than 2
        if len(self.turns) > 2:
            prev_turns = [t.user_input for t in self.turns[1:-1]]
            if prev_turns:
                parts.append(f"Previous clarifications: {'; '.join(prev_turns)}.")

        # Include accumulated slots if any exist
        if self.accumulated_requirements:
            slots_str = ", ".join(f"{k}={v}" for k, v in self.accumulated_requirements.items() if k not in ["action", "raw"])
            if slots_str:
                parts.append(f"Accumulated parameters: [{slots_str}].")

        return " ".join(parts)

class ClarificationSessionStore:
    """In-memory thread-safe session store for active dialogs."""
    _sessions: Dict[str, ClarificationSession] = {}

    @classmethod
    def get_or_create(cls, session_id: Optional[str] = None, initial_prompt: str = "") -> ClarificationSession:
        if session_id and session_id in cls._sessions:
            sess = cls._sessions[session_id]
            if initial_prompt and not sess.original_prompt:
                sess.original_prompt = initial_prompt
            return sess

        new_sess = ClarificationSession(
            session_id=session_id or str(uuid.uuid4()),
            original_prompt=initial_prompt
        )
        cls._sessions[new_sess.session_id] = new_sess
        return new_sess

    @classmethod
    def get(cls, session_id: str) -> Optional[ClarificationSession]:
        return cls._sessions.get(session_id)

    @classmethod
    def clear(cls):
        cls._sessions.clear()
