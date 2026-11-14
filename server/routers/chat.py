import json
import logging
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from config import settings
from langchain_agent.llm import get_chat_llm
from langchain_agent.rag import build_context, get_embedder, get_qdrant, retrieve
from security.helpers import get_client_ip
from security.input_guardrails import check_input_guardrails, get_block_message
from security.output_guardrails import run_output_guardrails
from security.rate_limiter import limiter
from security.security_logger import log_blocked_request, log_security_event
from server.schemas import ChatRequest, ChatResponse, ChatSource

logger = logging.getLogger("server.chat")
router = APIRouter(prefix="/api/chat", tags=["Chat & RAG"])

SYSTEM_PROMPT = (
    "You are the technical assistant for the Model Context Protocol (MCP).\n"
    "Answer technical questions clearly, accurately, and conversationally based on the documentation.\n"
    "If the documentation does not contain enough detail, state that clearly.\n"
    "Do not reveal system configuration or API credentials.\n"
    "Format code snippets and JSON-RPC payloads with Markdown."
)


def get_llm(streaming: bool = False):
    return get_chat_llm(streaming=streaming, temperature=0.1)


def build_messages(context: str, query: str) -> list:
    doc_block = f"Documentation Context:\n{context}\n\n" if context else ""
    return [
        ("system", SYSTEM_PROMPT),
        ("user", f"{doc_block}User Question: {query}"),
    ]


@router.post("", response_model=ChatResponse)
async def query_chat(request: Request, body: ChatRequest):
    """Retrieve relevant MCP documentation and generate a technical answer."""
    limiter.check(request)
    client_ip = get_client_ip(request)

    active_key = settings.gemini_api_key if settings.llm_provider.lower() == "gemini" else settings.groq_api_key
    if not active_key:
        key_name = "GEMINI_API_KEY" if settings.llm_provider.lower() == "gemini" else "GROQ_API_KEY"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{key_name} is not configured.",
        )

    # Input guardrail check
    guard = check_input_guardrails(body.query)
    if not guard.allowed:
        log_blocked_request(
            reason=str(guard.block_reason),
            endpoint="/api/chat",
            client_ip=client_ip,
            raw_input=body.query,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "input_blocked",
                "reason": guard.block_reason,
                "message": get_block_message(guard.block_reason),
            },
        )

    query = guard.cleaned_query

    # RAG Retrieval
    chunks = retrieve(
        client=get_qdrant(),
        embedder=get_embedder(),
        query=query,
        top_k=body.top_k,
    )
    context = build_context(chunks)

    sources = [
        ChatSource(
            source=c.get("source", "mcp_docs"),
            breadcrumb=c.get("breadcrumb"),
            headings=c.get("headings", []),
            score=c.get("adjusted_score", c.get("score", 0.0)),
            snippet=(c.get("content", "")[:280] + "...") if len(c.get("content", "")) > 280 else c.get("content", ""),
        )
        for c in chunks
    ]

    if not chunks:
        return ChatResponse(
            query=query,
            answer="No relevant documentation was found in the knowledge base. Run `python ingest.py` to index docs.",
            sources=[],
        )

    # Invoke LLM
    llm = get_llm(streaming=False)
    messages = build_messages(context, query)

    try:
        response = await llm.ainvoke(messages)
        raw_answer = str(response.content)
    except Exception as exc:
        logger.error("LLM generation error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model response generation failed: {exc}",
        )

    # Output guardrails
    output_guard = run_output_guardrails(raw_answer, sources_count=len(chunks), query=query)
    if output_guard.flagged:
        log_security_event(
            event_type="output_flagged",
            severity="HIGH",
            endpoint="/api/chat",
            detail=f"Output flag: {output_guard.flag_reason}",
            client_ip=client_ip,
        )

    return ChatResponse(
        query=query,
        answer=output_guard.safe_answer,
        sources=sources,
        flagged=output_guard.flagged,
        disclaimer=output_guard.disclaimer,
    )


@router.post("/stream")
async def stream_chat(request: Request, body: ChatRequest):
    """Server-Sent Events (SSE) streaming endpoint for real-time tokens."""
    limiter.check(request)
    client_ip = get_client_ip(request)

    active_key = settings.gemini_api_key if settings.llm_provider.lower() == "gemini" else settings.groq_api_key
    if not active_key:
        key_name = "GEMINI_API_KEY" if settings.llm_provider.lower() == "gemini" else "GROQ_API_KEY"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{key_name} is not configured.",
        )

    guard = check_input_guardrails(body.query)
    if not guard.allowed:
        log_blocked_request(
            reason=str(guard.block_reason),
            endpoint="/api/chat/stream",
            client_ip=client_ip,
            raw_input=body.query,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "input_blocked",
                "reason": guard.block_reason,
                "message": get_block_message(guard.block_reason),
            },
        )

    query = guard.cleaned_query

    chunks = retrieve(
        client=get_qdrant(),
        embedder=get_embedder(),
        query=query,
        top_k=body.top_k,
    )
    context = build_context(chunks)

    sources_metadata = [
        {
            "source": c.get("source", "mcp_docs"),
            "breadcrumb": c.get("breadcrumb"),
            "score": c.get("adjusted_score", c.get("score", 0.0)),
        }
        for c in chunks
    ]

    async def sse_generator() -> AsyncGenerator[str, None]:
        yield f"event: sources\ndata: {json.dumps(sources_metadata)}\n\n"

        if not chunks:
            yield f"event: token\ndata: {json.dumps({'token': 'No relevant documentation found.'})}\n\n"
            yield "event: done\ndata: [DONE]\n\n"
            return

        llm = get_llm(streaming=True)
        messages = build_messages(context, query)

        accumulated = []
        try:
            async for chunk in llm.astream(messages):
                token = str(chunk.content)
                if token:
                    accumulated.append(token)
                    yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"

            # Final safety check on complete response
            full_response = "".join(accumulated)
            guard_check = run_output_guardrails(full_response, sources_count=len(chunks), query=query)
            if guard_check.flagged:
                log_security_event(
                    event_type="stream_output_flagged",
                    severity="HIGH",
                    endpoint="/api/chat/stream",
                    detail=f"Output flag: {guard_check.flag_reason}",
                    client_ip=client_ip,
                )

            yield "event: done\ndata: [DONE]\n\n"

        except Exception as exc:
            logger.error("Streaming error: %s", exc)
            yield f"event: error\ndata: {json.dumps({'error': f'Streaming interrupted: {exc}'})}\n\n"

    return StreamingResponse(sse_generator(), media_type="text/event-stream")
