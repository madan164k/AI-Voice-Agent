import re
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

_ROOM_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_\-]{2,64}$")
_PARTICIPANT_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9 _\-]{1,50}$")


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.1.0"
    livekit_configured: bool
    qdrant_status: str
    qdrant_points: int
    models: Dict[str, bool]


class TokenRequest(BaseModel):
    room_name: str = Field(default="mcp-qa-room", min_length=2, max_length=64)
    participant_name: str = Field(default="User", min_length=1, max_length=50)
    participant_identity: Optional[str] = Field(default=None, max_length=64)

    @field_validator("room_name")
    @classmethod
    def validate_room_name(cls, v: str) -> str:
        clean = v.strip()
        if not _ROOM_NAME_PATTERN.match(clean):
            raise ValueError("Room name must be 2-64 alphanumeric characters, hyphens, or underscores.")
        return clean

    @field_validator("participant_name")
    @classmethod
    def validate_participant_name(cls, v: str) -> str:
        clean = v.strip()
        if not _PARTICIPANT_NAME_PATTERN.match(clean):
            raise ValueError("Participant name must be 1-50 characters.")
        return clean


class TokenResponse(BaseModel):
    server_url: str
    room_name: str
    participant_name: str
    token: str


class ChatSource(BaseModel):
    source: str
    breadcrumb: Optional[str] = None
    headings: Optional[List[str]] = None
    score: float
    snippet: str


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=10)
    stream: bool = Field(default=False)

    @field_validator("query")
    @classmethod
    def clean_query(cls, v: str) -> str:
        return v.strip()


class ChatResponse(BaseModel):
    query: str
    answer: str
    sources: List[ChatSource] = []
    flagged: bool = False
    disclaimer: Optional[str] = None


class STTResponse(BaseModel):
    text: str
    language: Optional[str] = "en"


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def clean_text(cls, v: str) -> str:
        return v.strip()


class KnowledgeStatusResponse(BaseModel):
    collection_name: str
    storage_path: str
    collection_exists: bool
    points_count: int
    available_documents: List[str]


class IngestResponse(BaseModel):
    status: str
    message: str
    docs_found: int


class SecurityEvent(BaseModel):
    event_type: str
    severity: str
    endpoint: str
    client_ip: Optional[str] = None
    detail: str
    raw_input_hash: Optional[str] = None
