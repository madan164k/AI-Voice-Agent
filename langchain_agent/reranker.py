import logging
from typing import List

from config import settings

logger = logging.getLogger("reranker")

from sentence_transformers import CrossEncoder
Reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


def rerank(
    query: str,
    candidates: List[dict],
    top_k: int = settings.top_k,
    cross_encoder=Reranker,
) -> List[dict]:
    """Rerank candidate chunks using cross-encoder relevance scoring."""
    
    model = cross_encoder

    texts = [c.get("chunk_text") or c.get("content", "") for c in candidates]
    pairs = [[query, text] for text in texts]

    try:
        ce_scores = model.predict(pairs)
        for chunk, score in zip(candidates, ce_scores):
            chunk["ce_score"] = round(float(score), 4)

        reranked = sorted(candidates, key=lambda x: x.get("ce_score", 0.0), reverse=True)
        return reranked[:top_k]
    except Exception as exc:
        logger.warning("Reranking failed, falling back to original order: %s", exc)
        return candidates[:top_k]


if __name__ == "__main__":
    print("--- Evaluating Reranker ---")
    mock_query = "How to handle stdio transport in MCP?"
    mock_candidates = [
        {"chunk_id": 1, "content": "Weather API allows fetching daily forecasts via REST.", "score": 0.82},
        {"chunk_id": 2, "content": "On stdio transports, stdout is strictly reserved for JSON-RPC messages.", "score": 0.74},
        {"chunk_id": 3, "content": "MCP Server can be run locally using standard input/output streams.", "score": 0.71},
    ]

    print(f"Query: {mock_query}\n")
    print("Before Reranking (Vector order):")
    for c in mock_candidates:
        print(f"  Chunk {c['chunk_id']} | Vector Score: {c['score']} | {c['content'][:60]}...")

    reranked = rerank(mock_query, mock_candidates, top_k=3)
    print("\nAfter Reranking (Cross-Encoder order):")
    for idx, c in enumerate(reranked, 1):
        print(f"  [{idx}] Chunk {c['chunk_id']} | CE Score: {c.get('ce_score')} | {c['content'][:60]}...")
