import json
import logging
import logging.handlers
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from security.helpers import hash_text

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "security_audit.log"

logger = logging.getLogger("security.audit")
logger.setLevel(logging.INFO)

if not logger.handlers:
    # Console stream
    console = logging.StreamHandler()
    console.setLevel(logging.WARNING)
    console.setFormatter(logging.Formatter("[%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(console)

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)

    class JsonFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:
            payload = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": record.levelname,
                "message": record.getMessage(),
            }
            if hasattr(record, "audit_data"):
                payload.update(record.audit_data)
            return json.dumps(payload, ensure_ascii=False)

    file_handler.setFormatter(JsonFormatter())
    logger.addHandler(file_handler)


def log_security_event(
    event_type: str,
    severity: str,
    endpoint: str,
    detail: str,
    client_ip: Optional[str] = None,
    raw_input: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    """Log structured security and audit event without logging raw sensitive inputs."""
    level_map = {
        "LOW": logging.INFO,
        "MEDIUM": logging.WARNING,
        "HIGH": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    level = level_map.get(severity.upper(), logging.WARNING)

    audit_data = {
        "event_type": event_type,
        "severity": severity.upper(),
        "endpoint": endpoint,
        "client_ip": client_ip or "unknown",
        "detail": detail,
    }
    if raw_input is not None:
        audit_data["input_hash"] = hash_text(raw_input)
    if extra:
        audit_data.update(extra)

    record = logging.LogRecord(
        name="security.audit",
        level=level,
        pathname="",
        lineno=0,
        msg=f"[{event_type}] {detail}",
        args=(),
        exc_info=None,
    )
    record.audit_data = audit_data
    logger.handle(record)


def log_blocked_request(
    reason: str,
    endpoint: str,
    client_ip: Optional[str] = None,
    raw_input: Optional[str] = None,
) -> None:
    log_security_event(
        event_type="request_blocked",
        severity="HIGH",
        endpoint=endpoint,
        detail=f"Blocked request: {reason}",
        client_ip=client_ip,
        raw_input=raw_input,
    )


def log_rate_limit_hit(endpoint: str, client_ip: Optional[str] = None) -> None:
    log_security_event(
        event_type="rate_limited",
        severity="MEDIUM",
        endpoint=endpoint,
        detail=f"Rate limit exceeded on {endpoint}",
        client_ip=client_ip,
    )
