import logging
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from config import settings
from langchain_agent.generator import build_context, generate_answer
from langchain_agent.reranker import rerank
from langchain_agent.retriever import cached_embedder, cached_qdrant, retrieve_candidates

logger = logging.getLogger("rag_pipeline")


def run_pipeline(
    query: str,
    top_k: int = settings.top_k,
    client=None,
    embedder=None,
) -> Dict[str, Any]:
    """Execute full RAG pipeline returning answer, context, chunks, and timing metrics."""
    start_time = time.perf_counter()

    # Step 1: Retrieval (Fetch oversampled hybrid candidates)
    t0 = time.perf_counter()
    candidates = retrieve_candidates(
        query=query,
        limit=max(top_k * 4, 8),
        client=client,
        embedder=embedder,
    )
    retrieval_ms = round((time.perf_counter() - t0) * 1000, 2)

    # Step 2: Reranking (Cross-Encoder precision re-score)
    t1 = time.perf_counter()
    top_chunks = rerank(query=query, candidates=candidates, top_k=top_k)
    rerank_ms = round((time.perf_counter() - t1) * 1000, 2)

    # Step 3: Context building
    context = build_context(top_chunks)

    # Step 4: Generation
    t2 = time.perf_counter()
    answer = generate_answer(query=query, context=context)
    generation_ms = round((time.perf_counter() - t2) * 1000, 2)

    total_latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    return {
        "query": query,
        "answer": answer,
        "context": context,
        "chunks": top_chunks,
        "candidates_count": len(candidates),
        "selected_chunks_count": len(top_chunks),
        "metrics": {
            "retrieval_ms": retrieval_ms,
            "rerank_ms": rerank_ms,
            "generation_ms": generation_ms,
            "total_ms": total_latency_ms,
        },
    }


def rag(
    query: str,
    top_k: int = settings.top_k,
    client=None,
    embedder=None,
) -> Tuple[str, str]:
    """Simple (answer, context) tuple interface for backwards compatibility."""
    result = run_pipeline(query=query, top_k=top_k, client=client, embedder=embedder)
    return result["answer"], result["context"]


if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "What is the difference between an MCP tool and an MCP resource?"
    print(f"--- Evaluating End-to-End RAG Pipeline ---")
    print(f"Query: {query}\n")

    res = run_pipeline(query)

    print("Answer:\n", res["answer"])
    print("\nMetrics:")
    for k, v in res["metrics"].items():
        print(f"  {k}: {v} ms")
    print(f"\nSelected Chunks: {res['selected_chunks_count']}")
