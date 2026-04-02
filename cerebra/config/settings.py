from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    """应用基础配置。"""

    app_name: str = "cerebra"
    app_env: str = "dev"
    log_level: str = "INFO"
    log_format: str = "text"


class WebRTCConfig(BaseSettings):
    """WebRTC 服务配置。"""

    host: str = "0.0.0.0"
    port: int = 8765


class ApiConfig(BaseSettings):
    """后端 API 服务配置。"""

    host: str = "0.0.0.0"
    port: int = 18080


class VoskConfig(BaseSettings):
    """Vosk ASR 配置。"""

    model_path: Path = Path("~/.cache/brain_cerebellum/vosk/vosk-model-small-cn-0.22").expanduser()
    model_url: str = "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip"
    silence_timeout: float = 1.5
    sample_rate: int = 16000


class BrainConfig(BaseSettings):
    """慢环脑模块配置。

    说明：API 协议遵循 OpenAI 风格，但底层供应方可不是 OpenAI。
    因此应始终通过 provider + base_url + api_key 显式配置。
    """

    provider: str = "custom-openai-compatible"
    base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    model: str = "gpt-4o-mini"
    temperature: float = 0.2
    max_tokens: int = 256
    system_prompt: str = "你是一个实时语音助手，回答要简洁、准确、可执行。"


class PostgresConfig(BaseSettings):
    """PostgreSQL 配置。"""

    dsn: str = "postgresql://postgres:postgres@localhost:5432/brain_cerebellum"


class RagConfig(BaseSettings):
    """RAG 检索配置。"""

    embedding_dim: int = 768
    top_k: int = 3


class TtsConfig(BaseSettings):
    """TTS 配置。"""

    provider: str = "dummy"
    sample_rate: int = 16000
    model_name: str = "damo/speech_sambert-hifigan_tts_zh-cn_16k"
    cache_dir: Path = Path("~/.cache/brain_cerebellum/sambert").expanduser()


class Settings(BaseSettings):
    """统一环境变量入口。"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="cerebra", alias="APP_NAME")
    app_env: str = Field(default="dev", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="text", alias="LOG_FORMAT")

    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=18081, alias="API_PORT")
    ruoyi_cerebra_callback_url: str = Field(default="", alias="RUOYI_CEREBRA_CALLBACK_URL")

    webrtc_host: str = Field(default="0.0.0.0", alias="WEBRTC_HOST")
    webrtc_port: int = Field(default=8765, alias="WEBRTC_PORT")

    vosk_model_path: Path = Field(default=Path("~/.cache/brain_cerebellum/vosk/vosk-model-small-cn-0.22").expanduser(), alias="VOSK_MODEL_PATH")
    vosk_model_url: str = Field(default="https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip", alias="VOSK_MODEL_URL")
    vosk_silence_timeout: float = Field(default=1.5, alias="VOSK_SILENCE_TIMEOUT")
    vosk_sample_rate: int = Field(default=16000, alias="VOSK_SAMPLE_RATE")

    brain_base_url: str = Field(default="https://api.openai.com/v1", alias="BRAIN_BASE_URL")
    brain_provider: str = Field(default="custom-openai-compatible", alias="BRAIN_PROVIDER")
    brain_api_key: str = Field(default="", alias="BRAIN_API_KEY")
    brain_model: str = Field(default="gpt-4o-mini", alias="BRAIN_MODEL")
    brain_temperature: float = Field(default=0.2, alias="BRAIN_TEMPERATURE")
    brain_max_tokens: int = Field(default=256, alias="BRAIN_MAX_TOKENS")

    postgres_dsn: str = Field(default="postgresql://postgres:postgres@localhost:5432/brain_cerebellum", alias="POSTGRES_DSN")
    rag_embedding_dim: int = Field(default=768, alias="RAG_EMBEDDING_DIM")

    tts_provider: str = Field(default="dummy", alias="TTS_PROVIDER")
    tts_sample_rate: int = Field(default=16000, alias="TTS_SAMPLE_RATE")
    tts_model_name: str = Field(default="damo/speech_sambert-hifigan_tts_zh-cn_16k", alias="TTS_MODEL_NAME")
    tts_cache_dir: Path = Field(default=Path("~/.cache/brain_cerebellum/sambert").expanduser(), alias="TTS_CACHE_DIR")

    def app(self) -> AppConfig:
        return AppConfig(
            app_name=self.app_name,
            app_env=self.app_env,
            log_level=self.log_level,
            log_format=self.log_format,
        )

    def api(self) -> ApiConfig:
        return ApiConfig(host=self.api_host, port=self.api_port)

    def webrtc(self) -> WebRTCConfig:
        return WebRTCConfig(host=self.webrtc_host, port=self.webrtc_port)

    def vosk(self) -> VoskConfig:
        return VoskConfig(
            model_path=self.vosk_model_path,
            model_url=self.vosk_model_url,
            silence_timeout=self.vosk_silence_timeout,
            sample_rate=self.vosk_sample_rate,
        )

    def brain(self) -> BrainConfig:
        return BrainConfig(
            provider=self.brain_provider,
            base_url=self.brain_base_url,
            api_key=self.brain_api_key,
            model=self.brain_model,
            temperature=self.brain_temperature,
            max_tokens=self.brain_max_tokens,
        )

    def postgres(self) -> PostgresConfig:
        return PostgresConfig(dsn=self.postgres_dsn)

    def rag(self) -> RagConfig:
        return RagConfig(embedding_dim=self.rag_embedding_dim)

    def tts(self) -> TtsConfig:
        return TtsConfig(
            provider=self.tts_provider,
            sample_rate=self.tts_sample_rate,
            model_name=self.tts_model_name,
            cache_dir=self.tts_cache_dir,
        )
