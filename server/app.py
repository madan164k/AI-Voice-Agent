import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from config import settings, validate_config
from langchain_agent.rag import get_qdrant
from server.middleware.cors_policy import add_cors_middleware
from server.middleware.security_headers import SecurityHeadersMiddleware
from server.routers.audio import router as audio_router
from server.routers.chat import router as chat_router
from server.routers.knowledge import router as knowledge_router
from server.routers.token import router as token_router
from server.schemas import HealthResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("server.app")

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting MCP Voice Agent API server...")
    for warning in validate_config():
        logger.warning("Config check: %s", warning)

    yield
    logger.info("Shutting down API server...")


app = FastAPI(
    title="MCP QA Voice Agent API",
    description="Backend API for MCP documentation search, voice synthesis, transcription, and WebRTC tokens.",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware)
add_cors_middleware(app)


@app.exception_handler(429)
async def rate_limit_handler(request: Request, exc):
    detail = getattr(exc, "detail", {})
    message = detail.get("message", "Rate limit reached. Please wait a moment.") if isinstance(detail, dict) else str(detail)
    retry_after = detail.get("retry_after_seconds", 60) if isinstance(detail, dict) else 60

    return JSONResponse(
        status_code=429,
        content={"error": "rate_limited", "message": message, "retry_after_seconds": retry_after},
        headers={"Retry-After": str(retry_after)},
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    logger.error("Unhandled error processing %s: %s", request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "message": "An unexpected server error occurred."},
    )


app.include_router(token_router)
app.include_router(chat_router)
app.include_router(audio_router)
app.include_router(knowledge_router)

if frontend_dir.exists():
    app.mount("/app", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")


@app.get("/", include_in_schema=False)
async def root():
    if frontend_dir.exists():
        return RedirectResponse(url="/app")
    return RedirectResponse(url="/docs")


@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    livekit_configured = bool(settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret)

    qdrant_status = "not_indexed"
    points = 0
    try:
        client = get_qdrant()
        col = client.get_collection(settings.collection_name)
        qdrant_status = "ready"
        points = col.points_count
    except Exception:
        pass

    piper_ready = Path(settings.piper_model_path).exists()
    whisper_ready = True

    return HealthResponse(
        status="ok",
        version="1.1.0",
        livekit_configured=livekit_configured,
        qdrant_status=qdrant_status,
        qdrant_points=points,
        models={
            "piper_tts": piper_ready,
            "whisper_stt": whisper_ready,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server.app:app", host="0.0.0.0", port=8000, reload=True)
