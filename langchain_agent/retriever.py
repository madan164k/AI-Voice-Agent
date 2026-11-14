import logging
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from fastembed import TextEmbedding
from qdrant_client import QdrantClient

from config import settings

logger = logging.getLogger("retriever")

RRF_K = 60
BM25_K1 = 1.5
BM25_B = 0.75
TOKEN_PATTERN = re.compile(r"\w+", re.UNICODE)
PAYLOAD_FIELDS = [
    "chunk_id",
    "source",
    "page",
    "breadcrumb",
    "content",
    "chunk_text",
    "has_code",
]


@dataclass
class BM25Index:
    documents: list[dict[str, Any]]
    term_frequencies: list[Counter[str]]
    document_lengths: list[int]
    document_frequencies: Counter[str]
    average_document_length: float


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.casefold())


def build_bm25_index_from_documents(
    documents: list[dict[str, Any]],
) -> BM25Index | None:
    indexed_documents = []
    term_frequencies = []
    document_lengths = []
    document_frequencies: Counter[str] = Counter()
    for document in documents:
        text = document.get("chunk_text") or document.get("content") or ""
        tokens = tokenize(text)
        if tokens:
            indexed_documents.append(document)
            frequencies = Counter(tokens)
            term_frequencies.append(frequencies)
            document_lengths.append(len(tokens))
            document_frequencies.update(frequencies.keys())

    if not indexed_documents:
        return None

    average_document_length = sum(document_lengths) / len(document_lengths)
    return BM25Index(
        documents=indexed_documents,
        term_frequencies=term_frequencies,
        document_lengths=document_lengths,
        document_frequencies=document_frequencies,
        average_document_length=average_document_length,
    )


def build_bm25_index(
    client: QdrantClient,
) -> BM25Index | None:
    documents = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=settings.collection_name,
            limit=512,
            offset=offset,
            with_payload=PAYLOAD_FIELDS,
            with_vectors=False,
        )
        documents.extend(point.payload or {} for point in points)
        if offset is None:
            break

    return build_bm25_index_from_documents(documents)


@lru_cache(maxsize=1)
def get_cached_bm25_index() -> BM25Index | None:
    logger.info("Building BM25 index from Qdrant collection %s", settings.collection_name)
    return build_bm25_index(get_qdrant())


def search_bm25(
    query: str,
    index: BM25Index | None,
    limit: int,
) -> list[dict[str, Any]]:
    query_tokens = tokenize(query)
    if not query_tokens or index is None:
        return []

    document_count = len(index.documents)
    scores = [0.0] * document_count
    for term in set(query_tokens):
        document_frequency = index.document_frequencies.get(term, 0)
        if not document_frequency:
            continue

        inverse_document_frequency = math.log(
            1 + (document_count - document_frequency + 0.5) / (document_frequency + 0.5)
        )
        for doc_idx, frequencies in enumerate(index.term_frequencies):
            term_frequency = frequencies.get(term, 0)
            if not term_frequency:
                continue

            normalization = BM25_K1 * (
                1 - BM25_B
                + BM25_B * index.document_lengths[doc_idx] / index.average_document_length
            )
            scores[doc_idx] += inverse_document_frequency * (
                term_frequency * (BM25_K1 + 1) / (term_frequency + normalization)
            )

    matches = [(idx, score) for idx, score in enumerate(scores) if score > 0]
    matches.sort(key=lambda result: result[1], reverse=True)

    return [
        {**index.documents[idx], "bm25_score": score}
        for idx, score in matches[:limit]
    ]


def candidate_key(candidate: dict[str, Any]) -> tuple[str, str]:
    chunk_id = candidate.get("chunk_id")
    if chunk_id is not None:
        return "chunk_id", str(chunk_id)
    return "text", str(candidate.get("chunk_text") or candidate.get("content") or "")


def fuse_candidates(
    vector_candidates: list[dict[str, Any]],
    bm25_candidates: list[dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    fused: dict[tuple[str, str], dict[str, Any]] = {}

    for ranked_candidates, score_name in (
        (vector_candidates, "vector_score"),
        (bm25_candidates, "bm25_score"),
    ):
        for rank, candidate in enumerate(ranked_candidates, start=1):
            key = candidate_key(candidate)
            entry = fused.setdefault(key, {"candidate": {}, "hybrid_score": 0.0})
            entry["candidate"].update(candidate)
            entry["candidate"][score_name] = candidate.get("score", candidate.get(score_name))
            entry["hybrid_score"] += 1.0 / (RRF_K + rank)

    ranked = sorted(fused.values(), key=lambda entry: entry["hybrid_score"], reverse=True)
    results = []
    for entry in ranked[:limit]:
        candidate = entry["candidate"]
        candidate["score"] = entry["hybrid_score"]
        candidate["hybrid_score"] = entry["hybrid_score"]
        results.append(candidate)
    return results


@lru_cache(maxsize=1)
def get_embedder() -> TextEmbedding:
    logger.info("Loading embedding model: %s", settings.embedding_model)
    return TextEmbedding(model_name=settings.embedding_model)


@lru_cache(maxsize=1)
def get_qdrant() -> QdrantClient:
    logger.info("Opening Qdrant at %s", settings.qdrant_path)
    return QdrantClient(path=settings.qdrant_path)


def assert_dim_matches(client: QdrantClient, embedder: TextEmbedding) -> None:
    coll_dim = client.get_collection(settings.collection_name).config.params.vectors.size
    probe_dim = next(embedder.embed(["dim probe"])).shape[0]
    if probe_dim != coll_dim:
        raise RuntimeError(
            f"Embedding dim {probe_dim} != collection dim {coll_dim}; "
            "re-run ingest or check settings.embedding_model."
        )


def retrieve_candidates(
    query: str,
    limit: int | None = None,
    score_threshold: float | None = None,
    client: QdrantClient | None = None,
    embedder: TextEmbedding | None = None,
) -> list[dict[str, Any]]:
    if limit is None:
        limit = getattr(settings, "candidate_k", settings.top_k * 4)
    if not query.strip() or limit <= 0:
        return []

    use_cached_bm25 = client is None
    client = client or get_qdrant()
    embedder = embedder or get_embedder()

    vector_candidates = []
    try:
        query_vector = next(embedder.embed([query])).tolist()
        hits = client.query_points(
            collection_name=settings.collection_name,
            query=query_vector,
            limit=limit,
            with_payload=PAYLOAD_FIELDS,
            score_threshold=score_threshold,
        ).points
        vector_candidates = [
            {**(hit.payload or {}), "score": float(hit.score)}
            for hit in hits
        ]
    except Exception:
        logger.exception("Vector retrieval failed for query=%r", query)

    try:
        if use_cached_bm25:
            bm25_index = get_cached_bm25_index()
        else:
            bm25_index = build_bm25_index(client)
        bm25_candidates = search_bm25(query, bm25_index, limit)
    except Exception:
        logger.exception("BM25 retrieval failed for query=%r", query)
        bm25_candidates = []

    return fuse_candidates(vector_candidates, bm25_candidates, limit)


# Backwards compatibility proxies
def cached_embedder() -> TextEmbedding:
    return get_embedder()


def cached_qdrant() -> QdrantClient:
    return get_qdrant()


if __name__ == "__main__":
    test_query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "What are MCP tools and resources?"
    print("--- Evaluating Retriever ---")
    print(f"Query: {test_query}\n")
    results = retrieve_candidates(test_query, limit=5)
    print(f"Retrieved {len(results)} candidate chunks:")
    for idx, c in enumerate(results, 1):
        print(f"[{idx}] Score: {c.get('score')} | Source: {c.get('source')} | Page: {c.get('page')}")
        snippet = (c.get("content") or "")[:120].replace("\n", " ")
        print(f"    Snippet: {snippet}...")
