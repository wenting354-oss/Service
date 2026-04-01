from __future__ import annotations

from dataclasses import dataclass


@dataclass
class VoiceAssistantScenario:
    name: str = "voice_assistant"
    description: str = "Basic voice assistant demo with fast/slow loop split"
