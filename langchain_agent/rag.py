from typing import List, Tuple

from config import settings
from langchain_agent.generator import build_context
from langchain_agent.rag_pipeline import rag, run_pipeline
from langchain_agent.reranker import rerank
from langchain_agent.retriever import (
    cached_embedder,
    cached_qdrant,
    get_embedder,
    get_qdrant,
    retrieve_candidates,
)


def retrieve(
    query: str,
    top_k: int = settings.top_k,
    client=None,
    embedder=None,
) -> List[dict]:
    """Retrieve top relevant chunks: hybrid search candidates + cross-encoder rerank."""
    candidates = retrieve_candidates(
        query=query,
        limit=max(top_k * 4, 8),
        client=client,
        embedder=embedder,
    )
    return rerank(query=query, candidates=candidates, top_k=top_k)


__all__ = [
    "cached_embedder",
    "cached_qdrant",
    "get_embedder",
    "get_qdrant",
    "retrieve",
    "build_context",
    "rag",
    "run_pipeline",
]
