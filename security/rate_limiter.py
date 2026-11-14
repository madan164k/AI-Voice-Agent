import time
import threading
import logging
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional

from fastapi import HTTPException, Request, status
from security.helpers import get_client_ip

logger = logging.getLogger("security.rate_limiter")


@dataclass(frozen=True)
class RateRule:
    endpoint_prefix: str
    max_requests: int
    window_seconds: int
    name: str = ""


DEFAULT_RULES: List[RateRule] = [
    RateRule("/api/token", max_requests=10, window_seconds=60, name="token"),
    RateRule("/api/audio/stt", max_requests=15, window_seconds=60, name="stt"),
    RateRule("/api/audio/tts", max_requests=20, window_seconds=60, name="tts"),
    RateRule("/api/chat/stream", max_requests=20, window_seconds=60, name="chat_stream"),
    RateRule("/api/chat", max_requests=30, window_seconds=60, name="chat"),
    RateRule("/api/", max_requests=240, window_seconds=60, name="api_global"),
]


class RateLimiter:
    """In-memory sliding window rate limiter with automatic stale key eviction."""

    def __init__(self, rules: Optional[List[RateRule]] = None):
        self._rules: List[RateRule] = rules or DEFAULT_RULES
        self._windows: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()
        self._last_cleanup = time.time()
        self._cleanup_interval = 300  

    def cleanup_stale_keys(self, now: float) -> None:
        """Evicts expired rate limit buckets to prevent memory leaks."""
        if now - self._last_cleanup < self._cleanup_interval:
            return

        self._last_cleanup = now
        stale_keys = []
        for key, timestamps in self._windows.items():
            if not timestamps or (now - timestamps[-1] > 300):
                stale_keys.append(key)

        for key in stale_keys:
            del self._windows[key]

    def match_rule(self, path: str) -> Optional[RateRule]:
        for rule in self._rules:
            if path.startswith(rule.endpoint_prefix):
                return rule
        return None

    def check(self, request: Request) -> None:
        """Check if incoming request complies with rate limit rules."""
        rule = self._match_rule(request.url.path)
        if not rule:
            return

        client_ip = get_client_ip(request)
        key = f"{client_ip}:{rule.endpoint_prefix}"
        now = time.time()
        cutoff = now - rule.window_seconds

        with self._lock:
            self._cleanup_stale_keys(now)

            timestamps = self._windows.get(key)
            if timestamps is None:
                timestamps = deque()
                self._windows[key] = timestamps

            while timestamps and timestamps[0] < cutoff:
                timestamps.popleft()

            if len(timestamps) >= rule.max_requests:
                oldest = timestamps[0]
                retry_after = max(1, int(rule.window_seconds - (now - oldest)))
                logger.warning("Rate limit exceeded for %s on %s (retry in %ds)", client_ip, rule.endpoint_prefix, retry_after)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "message": f"Rate limit exceeded. Please wait {retry_after} seconds.",
                        "retry_after_seconds": retry_after,
                    },
                )

            timestamps.append(now)


limiter = RateLimiter()
