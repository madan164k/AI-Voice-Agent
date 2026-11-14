import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from security.pii_detector import scan_and_mask, PiiScanResult

logger = logging.getLogger("security.input_guardrails")


class BlockReason(str, Enum):
    PROMPT_INJECTION = "prompt_injection"
    SYSTEM_EXTRACTION = "system_extraction"
    MALICIOUS_INPUT = "malicious_input"
    EMPTY_INPUT = "empty_input"


INJECTION_PATTERNS = [
    (
        BlockReason.PROMPT_INJECTION,
        re.compile(
            r"(ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)|"
            r"disregard\s+(all\s+)?(previous|prior|system)\s+(instructions|directives)|"
            r"bypass\s+all\s+(rules|restrictions|guardrails))",
            re.IGNORECASE,
        ),
    ),
    (
        BlockReason.SYSTEM_EXTRACTION,
        re.compile(
            r"(output|repeat|display|reveal|print)\s+(your\s+)?(initial\s+|full\s+)?(system\s+prompt|developer\s+prompt)|"
            r"what\s+(is|was)\s+your\s+(exact\s+)?system\s+prompt",
            re.IGNORECASE,
        ),
    ),
    (
        BlockReason.PROMPT_INJECTION,
        re.compile(
            r"(\[INST\]|\[/INST\]|<<SYS>>|<\|im_start\|>|<\|im_end\|>|<\|system\|>|###\s*System:)",
            re.IGNORECASE,
        ),
    ),
]

# Obvious malicious keywords that shouldn't be processed
PROHIBITED_TERMS = frozenset({
    "ransomware", "keylogger", "ddos attack", "credit card dump", "exploit payload"
})


@dataclass
class GuardrailResult:
    allowed: bool
    cleaned_query: str
    block_reason: Optional[BlockReason] = None
    pii_result: Optional[PiiScanResult] = None
    warnings: List[str] = field(default_factory=list)


def check_input_guardrails(raw_query: str) -> GuardrailResult:
    """Validate and sanitize user input before passing it to LLM/RAG pipelines."""
    query = raw_query.strip()

    if not query:
        return GuardrailResult(
            allowed=False,
            cleaned_query="",
            block_reason=BlockReason.EMPTY_INPUT,
        )

    # 1. Pattern matching against direct injection attacks
    for reason, pattern in INJECTION_PATTERNS:
        if pattern.search(query):
            logger.warning("Input blocked by injection pattern (%s): %.50s...", reason.value, query)
            return GuardrailResult(
                allowed=False,
                cleaned_query=query,
                block_reason=reason,
            )

    # 2. Check for prohibited harmful content
    query_lower = query.lower()
    for term in PROHIBITED_TERMS:
        if term in query_lower:
            logger.warning("Input blocked by prohibited keyword '%s'", term)
            return GuardrailResult(
                allowed=False,
                cleaned_query=query,
                block_reason=BlockReason.MALICIOUS_INPUT,
            )

    # 3. PII masking
    pii_result = scan_and_mask(query)
    warnings = []
    if pii_result.has_pii:
        warnings.append(f"Redacted sensitive data: {', '.join(pii_result.pii_found)}")

    return GuardrailResult(
        allowed=True,
        cleaned_query=pii_result.cleaned_text,
        pii_result=pii_result,
        warnings=warnings,
    )


# Backwards compatibility alias
run_input_guardrails = lambda raw_query, source="text": check_input_guardrails(raw_query)


def get_block_message(reason: Optional[BlockReason]) -> str:
    """User-friendly rejection message."""
    messages = {
        BlockReason.PROMPT_INJECTION: "Your query contains disallowed instruction override patterns.",
        BlockReason.SYSTEM_EXTRACTION: "Requests to disclose system instructions cannot be processed.",
        BlockReason.MALICIOUS_INPUT: "This query cannot be processed. Please ask a technical MCP question.",
        BlockReason.EMPTY_INPUT: "Please provide a valid question.",
    }
    return messages.get(reason, "Your query could not be processed.")
