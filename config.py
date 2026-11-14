import logging
import os
from typing import List
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

logger = logging.getLogger("config")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LiveKit
    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""

    # LLM Provider Selection ("groq" or "gemini")
    llm_provider: str = "gemini"

    # LLM (Groq)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # LLM (Google Gemini)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # RAG & Knowledge Base
    docs_dir: str = "docs"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    qdrant_path: str = "./data/qdrant"
    collection_name: str = "mcp_knowledge_base"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    top_k: int = 4
    candidate_k: int = 16

    # Voice Providers
    stt_provider: str = "whisper"
    tts_provider: str = "piper"

    # Local Whisper STT
    whisper_model: str = "tiny"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    stt_language: str = "en"

    # Local Piper TTS
    piper_model_path: str = "models/piper/en_US-lessac-medium.onnx"
    piper_config_path: str = "models/piper/en_US-lessac-medium.onnx.json"

    # Cloud Fallbacks
    stt_model: str = "deepgram/nova-3"
    tts_model: str = "inworld/inworld-tts-2"
    tts_voice: str = "Ashley"

    # Security & Limits
    allowed_origins: str = "http://localhost:3000,http://localhost:8000"
    max_audio_size_mb: int = 10
    enable_injection_guard: bool = True
    enable_pii_detection: bool = True
    security_log_level: str = "WARNING"

    @property
    def cors_origins(self) -> List[str]:
        if not self.allowed_origins:
            return ["http://localhost:3000", "http://localhost:8000"]
        return [origin.strip().rstrip("/") for origin in self.allowed_origins.split(",") if origin.strip()]


settings = Settings()

# Ensure critical environment variables are propagated to os.environ for client libraries
if settings.gemini_api_key:
    if not os.environ.get("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = settings.gemini_api_key
    if not os.environ.get("GOOGLE_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = settings.gemini_api_key
if settings.groq_api_key and not os.environ.get("GROQ_API_KEY"):
    os.environ["GROQ_API_KEY"] = settings.groq_api_key
if settings.livekit_api_key and not os.environ.get("LIVEKIT_API_KEY"):
    os.environ["LIVEKIT_API_KEY"] = settings.livekit_api_key
if settings.livekit_api_secret and not os.environ.get("LIVEKIT_API_SECRET"):
    os.environ["LIVEKIT_API_SECRET"] = settings.livekit_api_secret
if settings.livekit_url and not os.environ.get("LIVEKIT_URL"):
    os.environ["LIVEKIT_URL"] = settings.livekit_url


def validate_config() -> List[str]:
    """Validate runtime dependencies and configuration warnings."""
    warnings = []
    if settings.llm_provider.lower() == "gemini":
        if not settings.gemini_api_key:
            warnings.append("GEMINI_API_KEY / GOOGLE_API_KEY is not set. Chat and RAG endpoints will be unavailable.")
    else:
        if not settings.groq_api_key:
            warnings.append("GROQ_API_KEY is not set. Chat and RAG endpoints will be unavailable.")
    if not settings.livekit_api_key or not settings.livekit_api_secret:
        warnings.append("LIVEKIT_API_KEY / LIVEKIT_API_SECRET not set. WebRTC token generation will fail.")
    if not settings.enable_injection_guard:
        warnings.append("Input guardrails are disabled.")
    return warnings
