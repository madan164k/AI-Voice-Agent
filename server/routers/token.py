import logging
import uuid
from datetime import timedelta

from fastapi import APIRouter, HTTPException, Request, status
from livekit import api

from config import settings
from security.helpers import get_client_ip
from security.rate_limiter import limiter
from security.security_logger import log_security_event
from server.schemas import TokenRequest, TokenResponse

logger = logging.getLogger("server.token")
router = APIRouter(prefix="/api/token", tags=["LiveKit WebRTC Token"])


@router.post("", response_model=TokenResponse)
async def create_connection_token(request: Request, body: TokenRequest):
    """Generate signed LiveKit AccessToken for WebRTC room join."""
    limiter.check(request)
    client_ip = get_client_ip(request)

    if not settings.livekit_api_key or not settings.livekit_api_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LiveKit credentials are not configured.",
        )

    participant_identity = body.participant_identity or f"{body.participant_name}-{uuid.uuid4().hex[:6]}"

    log_security_event(
        event_type="token_issued",
        severity="LOW",
        endpoint="/api/token",
        detail=f"Issued token for room '{body.room_name}', identity '{participant_identity}'",
        client_ip=client_ip,
    )

    try:
        token = (
            api.AccessToken(
                api_key=settings.livekit_api_key,
                api_secret=settings.livekit_api_secret,
            )
            .with_identity(participant_identity)
            .with_name(body.participant_name)
            .with_ttl(timedelta(minutes=15))
            .with_grants(
                api.VideoGrants(
                    room_join=True,
                    room=body.room_name,
                    can_publish=True,
                    can_subscribe=True,
                )
            )
        )

        return TokenResponse(
            server_url=settings.livekit_url,
            room_name=body.room_name,
            participant_name=body.participant_name,
            token=token.to_jwt(),
        )
    except Exception as exc:
        logger.error("Token creation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate room token.",
        )
