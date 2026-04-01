from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
import time


class ActionType(str, Enum):
    TEXT_REPLY = "text_reply"
    TOOL_CALL = "tool_call"
    ROBOT_COMMAND = "robot_command"
    SILENCE = "silence"


class EventName(str, Enum):
    AUDIO_FRAME = "audio_frame"
    VIDEO_FRAME = "video_frame"

    ASR_PARTIAL = "asr_partial"
    ASR_FINAL = "asr_final"
    VL_PERCEPTION = "vl_perception"

    CONTEXT_READY = "context_ready"
    ACTION_READY = "action_ready"
    TOOL_EXECUTED = "tool_executed"

    BRAIN_TRIGGERED = "brain_triggered"
    BRAIN_OUTPUT = "brain_output"

    TTS_REQUEST = "tts_request"
    TTS_AUDIO_READY = "tts_audio_ready"

    MODULE_SWAPPED = "module_swapped"
    ERROR = "error"


@dataclass(frozen=True)
class Perception:
    source: str
    text: str
    confidence: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass(frozen=True)
class Context:
    perceptions: list[Perception]
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    task_id: Optional[str] = None
    brain_instruction: Optional[str] = None
    shared_state: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Action:
    type: ActionType
    payload: Any
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    latency_ms: Optional[float] = None


@dataclass(frozen=True)
class BrainOutput:
    instruction: str
    should_respond: bool = True
    tools_to_call: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass(frozen=True)
class Event:
    name: EventName
    payload: Any
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
