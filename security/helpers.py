import hashlib
from typing import Optional
from fastapi import Request


def get_client_ip(request: Request) -> str:
    """Extract client IP from request, supporting X-Forwarded-For headers."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def hash_text(text: str) -> str:
    """Generate truncated SHA-256 hash for sensitive input tracking."""
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:16]
