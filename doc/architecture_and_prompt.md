# Modular Real-Time Brain–Cerebellum Architecture

## Comprehensive Architecture Summary & Vibe Coding Prompt

---

## Part A: Architecture Summary

### A.1 Core Philosophy

Inspired by Unitree Robot's decision architecture and the VLA (Vision-Language-Action)
paradigm, this system implements a **Brain–Cerebellum hierarchical control architecture**.
The key insight is to **generalize the "A" (Action)** beyond robotic motor commands:

- **In embodied scenarios**: A = joint commands, velocity, end-effector poses.
- **In software/agent scenarios**: A = structured text, API calls, workflow instructions,
  tool invocations.

The **VL (Vision-Language) perception module** becomes a **general-purpose environment
perception layer** that generates text representations for downstream reasoning, and
can be hot-swapped per scenario (e.g., a lightweight OCR model for document processing
vs. a full scene-understanding model for robotics).

**Critical design constraint**: The fast loop (perception → action) MUST be real-time
(low tens of milliseconds). The brain (LLM) CAN be slower (hundreds of milliseconds
to seconds), invoked only when high-level planning, replanning, or knowledge retrieval
is needed.

### A.2 System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Browser)                        │
│  ┌──────────┐  ┌──────────────┐  ┌─────────────────────────┐    │
│  │  Camera   │  │  Microphone  │  │  Speaker / Display      │    │
│  └─────┬────┘  └──────┬───────┘  └───────────┬─────────────┘    │
│        │ (WebRTC video) │ (WebRTC audio)       │ (WebRTC audio)   │
└────────┼────────────────┼──────────────────────┼─────────────────┘
         │                │                      │
═════════╪════════════════╪══════════════════════╪══════════════════
         │        FastRTC WebRTC Transport       │
═════════╪════════════════╪══════════════════════╪══════════════════
         │                │                      ▼
         │                │           ┌──────────────────┐
         │                │           │  TTS (Sambert)   │
         │                │           └────────▲─────────┘
         │                │                    │ (text to speak)
         ▼                ▼                    │
┌────────────────┐  ┌─────────────┐   ┌───────┴──────────┐
│  VL Perception  │  │  ASR        │   │                  │
│  Module         │  │  (Vosk)     │   │  Event Bus       │
│  (Switchable)   │  │  + FFmpeg   │   │  (Core Loop)     │
└───────┬────────┘  └──────┬──────┘   └───────┬──────────┘
        │ (text)           │ (text)           │
        │  observation +   │  user            │
        │  perception_text │  speech_text     │
        ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────┐
│                  CEREBELLUM (Fast Loop)                   │
│  ┌──────────────┐    ┌──────────────────────────────┐   │
│  │ Skill Router │───▶│ Action/Text Policy Module    │   │
│  │ (Context     │    │ (Switchable per scenario)    │   │
│  │  Selector)   │    │                              │   │
│  └──────────────┘    └──────────┬───────────────────┘   │
│                                 │                       │
│  target: ≤50ms P99 latency      │ (action / text)       │
└─────────────────────────────────┼───────────────────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              │                   │                   │
              ▼                   ▼                   ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  Actuator /      │  │  Tool Executor   │  │  Text Output     │
│  Robot Interface │  │  (API/Script)    │  │  (to TTS/Display)│
└──────────────────┘  └──────────────────┘  └──────────────────┘
              │                   │                   │
              │    ┌──────────────┴────────────────┐  │
              │    │     Need Brain? (async gate)  │  │
              │    └──────────────┬────────────────┘  │
              │                   ▼                   │
              │    ┌──────────────────────────────┐  │
              │    │         BRAIN (Slow Loop)     │  │
              │    │  ┌────────┐  ┌────────────┐  │  │
              │    │  │  LLM   │  │  RAG       │  │  │
              │    │  │ (Local │  │ (pgvector  │  │  │
              │    │  │ /Remote│  │  + pgsql)  │  │  │
              │    │  └────────┘  └────────────┘  │  │
              │    │                              │  │
              │    │  target: ≤2-3s acceptable    │  │
              │    └──────────────┬───────────────┘  │
              │                   │                   │
              └───────────────────┼───────────────────┘
                                  │
                                  ▼
                    ┌──────────────────────────┐
                    │   Shared Memory / DB     │
                    │   (PostgreSQL)           │
                    │   - Task State           │
                    │   - Skill Registry       │
                    │   - Episode History      │
                    │   - User Preferences     │
                    └──────────────────────────┘
```

### A.3 The Three Loops

| Loop | Components | Latency Target | Trigger |
|------|-----------|----------------|---------|
| **Sensing Loop** | Camera/Mic → VL Module / ASR | ≤30ms | Every frame / audio chunk |
| **Cerebellum Loop** | Perception Text + Context → Skill Router → Policy → Action | ≤50ms P99 | Every perception cycle |
| **Brain Loop** | Task description + Memory + RAG → LLM → Plan/Instruction | ≤2-3s | On-demand (task start, replan, error recovery) |

### A.4 Key Design Principles

1. **Interface Uniformity**: Every module implements a standard input/output contract.
   Input = `Context` (observation, instruction, state). Output = `Action` (text/command/pose).
2. **Hot-Swappability**: VL models, action policies, LLM backends can be swapped at
   runtime via configuration, without restarting the system.
3. **Async Brain Invocation**: The cerebellum runs synchronously in the fast loop.
   The brain is invoked asynchronously and its results are injected on the next cycle.
4. **Shared State via PostgreSQL**: All modules read/write to a common DB, enabling
   loose coupling and persistence.
5. **Event-Driven Communication**: An internal event bus (asyncio-based) routes
   messages between modules with minimal overhead.

### A.5 Technology Stack Rationale

| Component | Technology | Why |
|-----------|-----------|-----|
| Real-Time Transport | **FastRTC** | WebRTC for browser-native low-latency A/V streaming; Python native; no client install |
| Speech Recognition | **Vosk + FFmpeg** | Fully offline, streaming-capable, lightweight, Chinese models available |
| Speech Synthesis | **Sambert** (ModelScope) | High-quality Chinese TTS, streaming-capable, local inference |
| Vector RAG | **pgvector** | Same DB as structured data, SQL-native, mature, HNSW indexing |
| Database | **PostgreSQL** | Single DB for all state (structured + vectors), ACID, mature tooling |
| Event Bus | **asyncio** (built-in) | Zero dependency, co-routine based, perfect fit for FastRTC's async model |
| LLM Interface | **OpenAI-compatible API** | Works with local (vLLM/ollama) or remote (GLM/OpenAI) backends |

---

## Part B: Vibe Coding Prompt

> **Copy everything below this line into your vibe coding tool.**

---

# Prompt: Build a Modular Real-Time Brain–Cerebellum Demo

## 1. Project Overview

Build a **modular, extensible demo** of a Brain–Cerebellum hierarchical architecture
for real-time multimodal interaction. The system receives audio/video from a browser via
WebRTC, performs speech recognition, runs perception and action policies in a fast loop,
invokes an LLM "brain" on demand, and returns speech output — all with clear module
boundaries and swappable components.

The demo should be a **fully runnable, self-contained Python project** that showcases
the architecture with a simple voice-interactive scenario (e.g., a virtual assistant
that can answer questions, perform simple tasks, and demonstrate the fast/slow loop
separation).

## 2. Technology Stack (Mandatory)

| Component | Library/Framework | Notes |
|-----------|------------------|-------|
| Real-time A/V transport | **FastRTC** (`fastrtc`) | WebRTC between browser and Python; use Stream class |
| Speech Recognition | **Vosk** (`vosk`) + **FFmpeg** (`ffmpeg-python`) | Offline streaming ASR; download model at startup if not present |
| Speech Synthesis | **Sambert** (`modelscope`) | Chinese TTS; use SambertHifigan pipeline from ModelScope |
| Database | **PostgreSQL** (`asyncpg` + `psycopg2`) | Single DB instance for both structured data and vectors |
| Vector RAG | **pgvector** | Enable extension; store document embeddings; HNSW index |
| LLM Client | **OpenAI-compatible API** | Support both local (vLLM/ollama at localhost) and remote endpoints |
| Async Runtime | **asyncio** (stdlib) | Core event loop; all I/O must be async |
| Config | **Pydantic** (`pydantic-settings`) | Typed configuration with `.env` file support |
| Logging | **structlog** | Structured JSON logging for all modules |

### Python Version: ≥ 3.10

## 3. Architecture & Module Specification

### 3.0 Project Structure

```
cerebra/
├── README.md
├── pyproject.toml              # Dependencies, project metadata
├── .env.example                # Template for environment variables
├── .env                        # (gitignored) actual config
├── config/
│   ├── __init__.py
│   ├── settings.py             # Pydantic Settings class
│   └── scenarios/              # Scenario-specific config overrides
│       ├── default.yaml
│       └── robot_assistant.yaml
├── core/
│   ├── __init__.py
│   ├── types.py                # Shared data types (Context, Action, Event)
│   ├── event_bus.py            # Async event bus implementation
│   ├── registry.py             # Module registry (register/discover swappable modules)
│   └── lifecycle.py            # Module base class with start/stop/reload
├── transport/
│   ├── __init__.py
│   ├── webrtc_server.py        # FastRTC Stream setup, audio/video handlers
│   └── audio_utils.py          # FFmpeg audio resampling/normalization utilities
├── perception/
│   ├── __init__.py
│   ├── base.py                 # Abstract VLPerceptor base class
│   ├── text_only.py            # Placeholder: pass-through text perception (no model)
│   ├── vosk_asr.py             # Vosk-based streaming ASR module
│   └── dummy_vision.py         # Placeholder VL module (returns frame description text)
├── cerebellum/
│   ├── __init__.py
│   ├── base.py                 # Abstract Policy base class
│   ├── skill_router.py         # Routes context to appropriate skill/policy
│   ├── text_policy.py          # Default: text reply policy (echo / simple rules)
│   └── tool_executor.py        # Executes registered tool calls from policies
├── brain/
│   ├── __init__.py
│   ├── base.py                 # Abstract Brain base class
│   ├── llm_brain.py            # LLM-based brain (OpenAI-compatible API)
│   └── rag.py                  # RAG retrieval using pgvector
├── memory/
│   ├── __init__.py
│   ├── db.py                   # Async PostgreSQL connection pool + migrations
│   ├── models.py               # SQLModel / SQLAlchemy table definitions
│   └── vector_store.py         # pgvector operations (upsert, query, index)
├── output/
│   ├── __init__.py
│   ├── base.py                 # Abstract Output base class
│   └── sambert_tts.py          # Sambert TTS module
├── scenarios/
│   ├── __init__.py
│   └── voice_assistant.py      # Demo scenario: voice chat assistant
├── utils/
│   ├── __init__.py
│   ├── download.py             # Model download helpers (Vosk, Sambert)
│   └── perf.py                 # Latency tracking / metrics
├── main.py                     # Entry point: load config, init modules, start server
└── tests/
    ├── __init__.py
    ├── test_event_bus.py
    ├── test_asr.py
    └── test_cerebellum.py
```

### 3.1 Core Types (`core/types.py`)

Define these immutable dataclasses (use `@dataclass(frozen=True)` or Pydantic BaseModel):

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
import time

class ActionType(Enum):
    TEXT_REPLY = "text_reply"          # Text for TTS + display
    TOOL_CALL = "tool_call"            # Structured tool invocation
    ROBOT_COMMAND = "robot_command"    # (Future) motor command
    SILENCE = "silence"                # No action needed

@dataclass
class Perception:
    """Output from any perception module (ASR, VL, etc.)."""
    source: str                        # e.g., "vosk_asr", "dummy_vision"
    text: str                          # Recognized/described text
    confidence: float = 1.0
    metadata: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

@dataclass
class Context:
    """The unified input to the cerebellum and brain."""
    perceptions: list[Perception]      # All perceptions in current cycle
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    task_id: Optional[str] = None
    brain_instruction: Optional[str] = None   # From last brain cycle
    shared_state: dict = field(default_factory=dict)

@dataclass
class Action:
    """Output from cerebellum policy."""
    type: ActionType
    payload: Any                       # str for TEXT_REPLY, dict for TOOL_CALL, etc.
    metadata: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    latency_ms: Optional[float] = None  # Measured by the policy

@dataclass
class BrainOutput:
    """Output from brain (LLM)."""
    instruction: str                    # New/updated instruction for cerebellum
    should_respond: bool = True         # Whether to trigger an immediate response
    tools_to_call: list[dict] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

class EventName(Enum):
    """All possible event types on the event bus."""
    # Input events
    AUDIO_FRAME = "audio_frame"
    VIDEO_FRAME = "video_frame"
    # Perception events
    ASR_PARTIAL = "asr_partial"
    ASR_FINAL = "asr_final"
    VL_PERCEPTION = "vl_perception"
    # Cerebellum events
    CONTEXT_READY = "context_ready"
    ACTION_READY = "action_ready"
    TOOL_EXECUTED = "tool_executed"
    # Brain events
    BRAIN_TRIGGERED = "brain_triggered"
    BRAIN_OUTPUT = "brain_output"
    # Output events
    TTS_REQUEST = "tts_request"
    TTS_AUDIO_READY = "tts_audio_ready"
    # System events
    MODULE_SWAPPED = "module_swapped"
    ERROR = "error"
```

### 3.2 Event Bus (`core/event_bus.py`)

- Implement as a **single-process, asyncio-based** publish/subscribe system.
- Supports **topic-based** subscription (subscribe to `EventName`).
- Supports **async handlers** (`async def handler(event)`).
- **IMPORTANT**: Do NOT use any external message queue (no Redis, no RabbitMQ).
  Use only `asyncio.Queue` internally.
- Provide `emit(event: Event)`, `on(event_name, handler)`, `off(event_name, handler)`.
- Include a **debug mode** that logs all events with timestamps and handler execution time.

```python
import asyncio
from typing import Callable, Coroutine
from collections import defaultdict

class EventBus:
    def __init__(self):
        self._handlers: dict[EventName, list[Callable]] = defaultdict(list)
        self._queue: asyncio.Queue = asyncio.Queue()
        self._running = False

    async def start(self):
        """Start the event processing loop."""
        self._running = True
        while self._running:
            event = await self._queue.get()
            for handler in self._handlers.get(event.name, []):
                try:
                    await handler(event)
                except Exception as e:
                    # Log error but don't crash the bus
                    structlog.get_logger().error("event_handler_error",
                        event=event.name, error=str(e))

    def emit(self, event):
        """Non-blocking: put event onto the queue."""
        self._queue.put_nowait(event)

    def on(self, event_name: EventName, handler: Callable):
        self._handlers[event_name].append(handler)

    def off(self, event_name: EventName, handler: Callable):
        self._handlers[event_name].remove(handler)

    async def stop(self):
        self._running = False
```

### 3.3 Module Registry (`core/registry.py`)

- A global registry that maps **role names** → **implementation classes**.
- Roles: `"asr"`, `"vl_perceptor"`, `"policy"`, `"tts"`, `"brain"`.
- At startup, load config to determine which implementation to use for each role.
- Provide `swap(role_name, new_impl_class)` for **hot-swapping** at runtime.
- Each registered module must implement `core.lifecycle.ModuleBase`:

```python
from abc import ABC, abstractmethod

class ModuleBase(ABC):
    @abstractmethod
    async def start(self, event_bus: EventBus, config): ...
    @abstractmethod
    async def stop(self): ...
    @abstractmethod
    async def reload(self, new_config): ...

    @property
    @abstractmethod
    def name(self) -> str: ...    # Unique module identifier
```

### 3.4 Transport Layer (`transport/webrtc_server.py`)

Using **FastRTC**, create a WebRTC stream that:

1. **Receives audio** from the browser microphone.
   - Convert to 16kHz mono 16-bit PCM (using FFmpeg via `ffmpeg-python` or
     `subprocess`) before feeding to Vosk.
   - Emit `EventName.AUDIO_FRAME` on each audio chunk.

2. **Receives video** from the browser camera.
   - Emit `EventName.VIDEO_FRAME` on each video frame.
   - (For the initial demo, video frames can be logged and optionally displayed;
     the VL perception module is a placeholder.)

3. **Sends audio back** to the browser speaker.
   - Listen for `EventName.TTS_AUDIO_READY` events.
   - Stream audio chunks back through the WebRTC connection.

4. **Provides a simple web UI** (HTML page) embedded in the Python server:
   - Audio/video controls (mute, camera on/off).
   - A text display showing: recognized speech, brain responses, active modules.
   - A simple status panel showing module names, latency metrics, and swap controls.

```python
from fastrtc import Stream, AdditionalOutputs

# FastRTC stream handler pattern:
async def process_audio(audio: tuple[int, numpy.ndarray]):
    """Called by FastRTC for each audio chunk from browser.
    audio: (sample_rate, numpy_array)
    Returns: audio chunk to play back (or None for silence).
    """
    # 1. Resample to 16kHz if needed
    # 2. Emit AUDIO_FRAME event
    # 3. Check if there's TTS audio to return
    ...

stream = Stream(
    handler=process_audio,
    modality="audio",
    mode="send-receive",
    additional_outputs_handler=...,
)
```

**IMPORTANT FastRTC notes**:
- Use the `Stream` class with `modality="audio"` and `mode="send-receive"`.
- The handler receives `(sample_rate, numpy.ndarray[int16])` tuples.
- Return a `(sample_rate, numpy.ndarray[int16])` tuple to play audio back.
- Use `AdditionalOutputs` for sending side-channel data (text status updates).
- Set up ICE servers for NAT traversal (use Google's free STUN server by default).

### 3.5 ASR Module (`perception/vosk_asr.py`)

- **Model**: Vosk small Chinese model (or configurable via settings).
- **Download**: On first run, download the model from `https://alphacephei.com/vosk/models`
  to a local cache directory (e.g., `~/.cache/cerebra/vosk/`).
- **Processing**:
  - Subscribe to `EventName.AUDIO_FRAME`.
  - Feed 16kHz PCM chunks to `vosk.KaldiRecognizer`.
  - On partial results: emit `EventName.ASR_PARTIAL` with partial text.
  - On final results: emit `EventName.ASR_FINAL` with `Perception(source="vosk_asr", text=...)`.
- **VAD (Voice Activity Detection)**: Use Vosk's built-in VAD. Only emit events when
  speech is detected. Add a configurable silence timeout (default: 1.5s) to determine
  when an utterance is "final".

```python
import vosk
import json
import numpy as np

class VoskASR(ModuleBase):
    name = "vosk_asr"

    async def start(self, event_bus, config):
        self.event_bus = event_bus
        self.model = vosk.Model(config.vosk.model_path)
        self.recognizer = vosk.KaldiRecognizer(self.model, 16000)
        self.silence_timeout = config.vosk.silence_timeout
        self.event_bus.on(EventName.AUDIO_FRAME, self._on_audio)

    async def _on_audio(self, event):
        audio_data = event.payload  # bytes or numpy array
        self.recognizer.AcceptWaveform(audio_data)
        result = json.loads(self.recognizer.Result())
        if result.get("text", "").strip():
            perception = Perception(source="vosk_asr", text=result["text"])
            self.event_bus.emit(Event(EventName.ASR_FINAL, perception))
```

### 3.6 VL Perception Module (`perception/dummy_vision.py` for demo)

For the **initial demo**, implement a placeholder that:
- Subscribes to `EventName.VIDEO_FRAME`.
- Uses a simple heuristic or tiny model to describe the scene.
- For example: detect if there's motion, or just return a timestamp + frame info.
- Emits `EventName.VL_PERCEPTION`.

**The real VL module is designed to be swapped in later** (e.g., SmolVLM, Qwen2.5-VL,
PaliGemma via ONNX). The interface must be ready:

```python
class VLPerceptor(ModuleBase):
    """Abstract base for any vision-language perception module."""

    @abstractmethod
    async def perceive(self, image: np.ndarray, instruction: str = "") -> Perception:
        """Process an image and return a text perception."""
        ...
```

### 3.7 Cerebellum — Skill Router (`cerebellum/skill_router.py`)

The **Skill Router** is the heart of the fast loop. On each cycle:

1. Collect all `Perception` objects from the current cycle (from ASR, VL, etc.).
2. Assemble a `Context` object.
3. Check if there is a pending `BrainOutput` (from the async brain loop).
   If so, inject `brain_instruction` into the context.
4. Route to the currently active `Policy` module.
5. Emit `EventName.ACTION_READY` with the resulting `Action`.

**Routing logic** (simplified for demo):
- If `brain_instruction` is set: use it as the response directly (text reply).
- If only ASR perception exists: route to the default text policy.
- If VL perception exists: append to context and let policy decide.

```python
class SkillRouter(ModuleBase):
    name = "skill_router"

    async def start(self, event_bus, config):
        self.event_bus = event_bus
        self.policy = TextPolicy()  # Default policy
        self.pending_brain_output = None
        self.event_bus.on(EventName.ASR_FINAL, self._on_perception)
        self.event_bus.on(EventName.VL_PERCEPTION, self._on_perception)
        self.event_bus.on(EventName.BRAIN_OUTPUT, self._on_brain_output)

    async def _on_perception(self, event):
        perception = event.payload
        context = Context(perceptions=[perception])
        if self.pending_brain_output:
            context.brain_instruction = self.pending_brain_output.instruction
            self.pending_brain_output = None

        start = time.time()
        action = await self.policy.act(context)
        action.latency_ms = (time.time() - start) * 1000

        self.event_bus.emit(Event(EventName.ACTION_READY, action))
```

### 3.8 Cerebellum — Default Policy (`cerebellum/text_policy.py`)

A simple rule-based policy for the demo:

```python
class TextPolicy:
    """Simple rule-based policy. Returns text replies or triggers brain."""

    async def act(self, context: Context) -> Action:
        # Extract text from perceptions
        texts = [p.text for p in context.perceptions if p.text.strip()]

        if not texts:
            return Action(type=ActionType.SILENCE, payload=None)

        user_input = " ".join(texts)

        # Rule 1: Greetings
        if any(g in user_input for g in ["你好", "嗨", "hello", "hi"]):
            return Action(type=ActionType.TEXT_REPLY,
                         payload="你好！我是你的语音助手。有什么可以帮你的吗？")

        # Rule 2: Questions that need the brain
        if any(q in user_input for q in ["？", "?", "什么", "怎么", "为什么", "多少"]):
            return Action(type=ActionType.TOOL_CALL,
                         payload={"tool": "ask_brain", "query": user_input})

        # Rule 3: Default echo
        return Action(type=ActionType.TEXT_REPLY,
                     payload=f"你说的是：{user_input}")

    # NOTE: This policy is intentionally simple.
    # In production, replace with a fine-tuned VLA/policy model
    # loaded via the Module Registry.
```

### 3.9 Tool Executor (`cerebellum/tool_executor.py`)

Subscribes to `EventName.ACTION_READY`. If `action.type == TOOL_CALL`:

- `"ask_brain"`: Emit `EventName.BRAIN_TRIGGERED` with the query. The response
  comes back asynchronously via `EventName.BRAIN_OUTPUT`.
- Future tools: `"search_rag"`, `"call_api"`, `"send_robot_command"`, etc.
  Each tool is a registered async function.

```python
class ToolExecutor(ModuleBase):
    name = "tool_executor"

    async def start(self, event_bus, config):
        self.event_bus = event_bus
        self.tools = {
            "ask_brain": self._ask_brain,
        }
        self.event_bus.on(EventName.ACTION_READY, self._on_action)

    async def _on_action(self, event):
        action = event.payload
        if action.type == ActionType.TOOL_CALL:
            tool_name = action.payload.get("tool")
            tool_fn = self.tools.get(tool_name)
            if tool_fn:
                await tool_fn(action.payload)

    async def _ask_brain(self, params: dict):
        self.event_bus.emit(Event(EventName.BRAIN_TRIGGERED, params))
```

### 3.10 Brain — LLM Client (`brain/llm_brain.py`)

Subscribes to `EventName.BRAIN_TRIGGERED`. On trigger:

1. Build prompt from: user query + RAG context (if any) + system prompt.
2. Call LLM via **OpenAI-compatible API** (configurable base_url).
   - Local: `http://localhost:8000/v1` (vLLM) or `http://localhost:11434/v1` (ollama).
   - Remote: any OpenAI-compatible endpoint.
3. Parse response into `BrainOutput`.
4. If `should_respond`, emit `EventName.BRAIN_OUTPUT`.
5. Track latency; log token usage.

```python
import openai
import structlog

class LLMBrain(ModuleBase):
    name = "llm_brain"

    async def start(self, event_bus, config):
        self.event_bus = event_bus
        self.config = config.brain
        self.client = openai.AsyncOpenAI(
            base_url=self.config.base_url,
            api_key=self.config.api_key,
        )
        self.system_prompt = self.config.system_prompt
        self.event_bus.on(EventName.BRAIN_TRIGGERED, self._on_trigger)
        self.rag = RAGRetriever(config.rag)

    async def _on_trigger(self, event):
        query = event.payload.get("query", "")

        # RAG retrieval
        rag_context = await self.rag.retrieve(query, top_k=3)

        # Build messages
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"参考资料：\n{rag_context}\n\n用户问题：{query}"}
        ]

        start = time.time()
        response = await self.client.chat.completions.create(
            model=self.config.model_name,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        latency = (time.time() - start) * 1000

        reply = response.choices[0].message.content
        brain_out = BrainOutput(instruction=reply, should_respond=True)
        self.event_bus.emit(Event(EventName.BRAIN_OUTPUT, brain_out))
        structlog.get_logger().info("brain_response", latency_ms=latency,
                                     tokens=response.usage)
```

### 3.11 RAG (`brain/rag.py`)

Using **pgvector**:

1. On startup, ensure `pgvector` extension is enabled.
2. Create table `documents` with columns: `id`, `content`, `embedding` (vector),
   `metadata` (JSONB), `created_at`.
3. Create HNSW index on `embedding`.
4. Provide `retrieve(query: str, top_k: int) -> str`:
   - Embed query using the same embedding model as documents.
   - Cosine similarity search via pgvector.
   - Return concatenated top-k documents as context string.

**For the demo**: Pre-populate with a small set of example documents
(e.g., FAQ, system capabilities description). Provide a CLI command to ingest
new documents from a text file.

```python
import asyncpg

class RAGRetriever:
    def __init__(self, config):
        self.pool = None
        self.config = config

    async def initialize(self, db_pool: asyncpg.Pool):
        self.pool = db_pool
        await self.pool.execute("CREATE EXTENSION IF NOT EXISTS vector")
        await self.pool.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id SERIAL PRIMARY KEY,
                content TEXT NOT NULL,
                embedding vector(768),
                metadata JSONB DEFAULT '{}',
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        await self.pool.execute("""
            CREATE INDEX IF NOT EXISTS docs_embedding_idx
            ON documents USING hnsw (embedding vector_cosine_ops)
        """)

    async def retrieve(self, query: str, top_k: int = 3) -> str:
        query_embedding = await self._embed(query)
        rows = await self.pool.fetch("""
            SELECT content, 1 - (embedding <=> $1::vector) as similarity
            FROM documents
            ORDER BY embedding <=> $1::vector
            LIMIT $2
        """, query_embedding, top_k)
        return "\n---\n".join(r["content"] for r in rows)

    async def _embed(self, text: str) -> list[float]:
        """Embed text using configured embedding model.
        For demo, can use sentence-transformers locally or an API."""
        ...
```

### 3.12 TTS — Sambert (`output/sambert_tts.py`)

- **Model**: Load Sambert-HiFiGAN from ModelScope.
- **Download**: On first run, download model to local cache.
- **Processing**:
  - Subscribe to `EventName.ACTION_READY` (if type == TEXT_REPLY or from BrainOutput).
  - Synthesize text to audio (16kHz PCM).
  - Emit `EventName.TTS_AUDIO_READY` with PCM audio data.
- **Optimization**: Use streaming synthesis if supported, to reduce first-byte latency.

```python
from modelscope.pipelines import pipeline
from modelscope.utils.constant import Tasks
import numpy as np

class SambertTTS(ModuleBase):
    name = "sambert_tts"

    async def start(self, event_bus, config):
        self.event_bus = event_bus
        # Load Sambert TTS pipeline from ModelScope
        self.tts_pipeline = pipeline(
            task=Tasks.text_to_speech,
            model=config.tts.model_name,  # e.g., "damo/speech_sambert-hifigan_tts_zh-cn_16k"
        )
        self.event_bus.on(EventName.ACTION_READY, self._on_action)
        self.event_bus.on(EventName.BRAIN_OUTPUT, self._on_brain_output)

    async def _synthesize(self, text: str) -> tuple[int, np.ndarray]:
        """Returns (sample_rate, audio_array)."""
        result = self.tts_pipeline(text)
        # Extract PCM from ModelScope output format
        # ... convert to 16kHz mono int16 numpy array ...
        return 16000, audio_array

    async def _on_action(self, event):
        action = event.payload
        if action.type == ActionType.TEXT_REPLY:
            sr, audio = await self._synthesize(action.payload)
            self.event_bus.emit(Event(
                EventName.TTS_AUDIO_READY,
                payload={"sample_rate": sr, "audio": audio}
            ))
```

### 3.13 Database / Memory (`memory/`)

Use **asyncpg** for async PostgreSQL access:

- `memory/db.py`: Connection pool manager. Create pool on startup.
- `memory/models.py`: Table definitions using SQL DDL strings (or SQLModel if preferred).
  Tables:
  - `sessions`: session_id, user_id, started_at, ended_at, config.
  - `episodes`: id, session_id, timestamp, perceptions (JSONB), actions (JSONB),
    brain_outputs (JSONB), latencies (JSONB).
  - `documents`: id, content, embedding (pgvector), metadata (JSONB), created_at.
  - `module_registry`: role_name, impl_class, config, active_since.
- `memory/vector_store.py`: Thin wrapper around pgvector queries.

**IMPORTANT**: On application startup:
1. Create all tables if they don't exist (idempotent migrations).
2. Enable pgvector extension.
3. Pre-populate example documents for RAG demo.

### 3.14 Configuration (`config/settings.py`)

Use **pydantic-settings** with environment variable support:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from pathlib import Path

class VoskConfig(BaseSettings):
    model_path: Path = Path("~/.cache/cerebra/vosk/vosk-model-cn").expanduser()
    model_url: str = "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip"
    silence_timeout: float = 1.5
    sample_rate: int = 16000

class TTSConfig(BaseSettings):
    model_name: str = "damo/speech_sambert-hifigan_tts_zh-cn_16k"
    cache_dir: Path = Path("~/.cache/cerebra/sambert").expanduser()
    sample_rate: int = 16000

class BrainConfig(BaseSettings):
