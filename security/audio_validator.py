import logging
from dataclasses import dataclass

logger = logging.getLogger("security.audio_validator")

MAX_AUDIO_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB limit
MIN_AUDIO_SIZE_BYTES: int = 100

ALLOWED_MIME_TYPES = frozenset({
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/ogg",
    "audio/webm",
    "audio/mp4",
    "audio/m4a",
    "audio/aac",
    "audio/flac",
    "application/octet-stream",
})

_AUDIO_SIGNATURES = [
    (0, b"RIFF", "WAV"),
    (0, b"\xff\xfb", "MP3"),
    (0, b"\xff\xf3", "MP3"),
    (0, b"\xff\xf2", "MP3"),
    (0, b"ID3", "MP3/ID3"),
    (0, b"OggS", "OGG"),
    (0, b"\x1a\x45\xdf\xa3", "WebM/MKV"),
    (4, b"ftyp", "MP4/M4A"),
    (0, b"fLaC", "FLAC"),
]

_DISALLOWED_EXTENSIONS = frozenset({
    ".php", ".py", ".js", ".exe", ".sh", ".bat", ".cmd",
    ".html", ".htm", ".xml", ".svg", ".zip", ".tar", ".gz"
})


@dataclass
class AudioValidationResult:
    valid: bool
    error_message: str = ""
    detected_format: str = "unknown"
    file_size_bytes: int = 0


def validate_audio_file(
    filename: str,
    content_type: str,
    file_bytes: bytes,
) -> AudioValidationResult:
    """Validate uploaded audio size, extension, and binary header before STT processing."""
    size = len(file_bytes)

    if size < MIN_AUDIO_SIZE_BYTES:
        return AudioValidationResult(valid=False, error_message="Uploaded audio is empty or too small.")

    if size > MAX_AUDIO_SIZE_BYTES:
        limit_mb = MAX_AUDIO_SIZE_BYTES // (1024 * 1024)
        return AudioValidationResult(
            valid=False,
            error_message=f"Audio file exceeds {limit_mb}MB limit.",
            file_size_bytes=size,
        )

    # Check for path traversal or executable extensions
    fn_lower = (filename or "").lower()
    if ".." in fn_lower or any(fn_lower.endswith(ext) for ext in _DISALLOWED_EXTENSIONS):
        return AudioValidationResult(valid=False, error_message="Invalid file extension.", file_size_bytes=size)

    # Check magic bytes
    detected_format = None
    header = file_bytes[:16]
    for offset, sig, name in _AUDIO_SIGNATURES:
        end = offset + len(sig)
        if len(header) >= end and header[offset:end] == sig:
            detected_format = name
            break

    # If no magic bytes matched and MIME is not an allowed audio type, reject
    normalized_mime = (content_type or "").split(";")[0].strip().lower()
    if not detected_format and normalized_mime not in ALLOWED_MIME_TYPES:
        return AudioValidationResult(
            valid=False,
            error_message="Unsupported audio file format.",
            file_size_bytes=size,
        )

    return AudioValidationResult(
        valid=True,
        detected_format=detected_format or "unknown_audio",
        file_size_bytes=size,
    )
