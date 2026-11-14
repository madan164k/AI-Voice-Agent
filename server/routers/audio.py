import io
import logging
import os
import tempfile
import threading
import wave
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status
from fastapi.responses import Response

from config import settings
from security.audio_validator import validate_audio_file
from security.helpers import get_client_ip
from security.input_guardrails import check_input_guardrails, get_block_message
from security.output_guardrails import sanitize_for_tts
from security.rate_limiter import limiter
from security.security_logger import log_blocked_request
from server.schemas import STTResponse, TTSRequest

logger = logging.getLogger("server.audio")
router = APIRouter(prefix="/api/audio", tags=["Audio (STT & TTS)"])

piper_voice = None
whisper_model = None
model_lock = threading.Lock()


def get_piper_voice():
    global piper_voice
    if piper_voice is None:
        with model_lock:
            if piper_voice is None:
                model_p = Path(settings.piper_model_path)
                if not model_p.exists():
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail=f"Piper voice model not found at '{settings.piper_model_path}'. Run `python download_models.py`.",
                    )
                cfg_p = Path(settings.piper_config_path)
                if not cfg_p.exists():
                    alt = model_p.with_suffix(".onnx.json")
                    if alt.exists():
                        cfg_p = alt

                from piper import PiperVoice
                piper_voice = PiperVoice.load(str(model_p), config_path=str(cfg_p) if cfg_p.exists() else None)
    return piper_voice


def _patch_pyav_metadata_errors():
    """PyAV 14+ removed the 'metadata_errors' parameter from av.open()."""
    try:
        import av
        if hasattr(av, "open"):
            orig_open = av.open

            def safe_open(*args, **kwargs):
                kwargs.pop("metadata_errors", None)
                return orig_open(*args, **kwargs)

            av.open = safe_open
            if hasattr(av, "container") and hasattr(av.container, "open"):
                av.container.open = safe_open
    except Exception:
        pass


def get_whisper_model():
    global whisper_model
    if whisper_model is None:
        with model_lock:
            if whisper_model is None:
                _patch_pyav_metadata_errors()
                from faster_whisper import WhisperModel
                try:
                    whisper_model = WhisperModel(
                        settings.whisper_model,
                        device=settings.whisper_device,
                        compute_type=settings.whisper_compute_type,
                    )
                except Exception as exc:
                    logger.warning(
                        "Failed to load Faster-Whisper with compute_type=%s: %s. Retrying with 'default'...",
                        settings.whisper_compute_type,
                        exc,
                    )
                    try:
                        whisper_model = WhisperModel(
                            settings.whisper_model,
                            device=settings.whisper_device,
                            compute_type="default",
                        )
                    except Exception as fallback_exc:
                        logger.error("Failed to load Faster-Whisper: %s", fallback_exc)
                        raise HTTPException(
                            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail=f"Speech transcription service is currently unavailable: {fallback_exc}",
                        )
    return whisper_model


@router.post("/tts")
async def text_to_speech(request: Request, body: TTSRequest):
    """Synthesize text to speech using local Piper ONNX model."""
    limiter.check(request)

    clean_text = sanitize_for_tts(body.text)
    if not clean_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid text to synthesize after cleaning.",
        )

    voice = get_piper_voice()
    wav_io = io.BytesIO()

    try:
        with wave.open(wav_io, "wb") as wav_file:
            voice.synthesize_wav(clean_text, wav_file)
        wav_io.seek(0)

        return Response(
            content=wav_io.read(),
            media_type="audio/wav",
            headers={"Content-Disposition": 'inline; filename="synthesized.wav"'},
        )
    except Exception as exc:
        logger.error("TTS synthesis error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Audio synthesis failed.",
        )


@router.post("/stt", response_model=STTResponse)
async def speech_to_text(request: Request, file: UploadFile = File(...)):
    """Transcribe uploaded audio file to text using Whisper."""
    limiter.check(request)
    client_ip = get_client_ip(request)

    audio_bytes = await file.read()
    validation = validate_audio_file(
        filename=file.filename or "recording.wav",
        content_type=file.content_type or "audio/wav",
        file_bytes=audio_bytes,
    )

    if not validation.valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=validation.error_message)

    whisper = get_whisper_model()
    suffix = Path(file.filename or "recording.webm").suffix or ".webm"
    temp_file = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)

    try:
        temp_file.write(audio_bytes)
        temp_file.flush()
        temp_file.close()

        segments, info = whisper.transcribe(
            temp_file.name,
            beam_size=1,
            language=settings.stt_language if settings.stt_language != "auto" else None,
        )
        transcript = " ".join(seg.text.strip() for seg in segments).strip()
    except Exception as exc:
        logger.error("Transcription error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Speech recognition failed to process audio: {exc}",
        )
    finally:
        if os.path.exists(temp_file.name):
            try:
                os.remove(temp_file.name)
            except OSError:
                pass

    # Validate transcribed text with input guardrails
    guard = check_input_guardrails(transcript)
    if not guard.allowed:
        log_blocked_request(
            reason=str(guard.block_reason),
            endpoint="/api/audio/stt",
            client_ip=client_ip,
            raw_input=transcript,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "transcription_blocked",
                "reason": guard.block_reason,
                "message": get_block_message(guard.block_reason),
            },
        )

    return STTResponse(text=guard.cleaned_query, language=info.language if info else "en")
