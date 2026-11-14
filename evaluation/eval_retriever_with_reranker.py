import json
import sys
from pathlib import Path
from dotenv import load_dotenv
import os

from deepeval import evaluate
from deepeval.evaluate import AsyncConfig
from deepeval.test_case import LLMTestCase
from deepeval.metrics import ContextualRecallMetric, ContextualPrecisionMetric

# Project root path add karein
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import settings
from langchain_agent.retriever import retrieve_candidates
from langchain_agent.reranker import rerank
from  deepeval.models import GeminiModel
load_dotenv(ROOT / ".env")
 
# ── Paths & Settings ──────────────────────────────────────────────────────────
GOLDEN_PATH = ROOT / "D:\\AI Voice Agent\\goldens\\retriever_goldens.json"
JUDGE_MODEL = GeminiModel(
    model="gemini-2.5-flash",
    temperature=0,
    api_key=settings.gemini_api_key
)
THRESHOLD = 0.7
CANDIDATE_K = 16             
TOP_K = 5                    


# ── Reranking Retriever Class ─────────────────────────────────────────────────
class RerankingRetriever:
    """
    Two-stage retriever:
    1. Hybrid Search: Qdrant se candidate_k (16) chunks nikalta hai.
    2. Cross-Encoder: SentenceTransformers model se chunks ko rerank karke top_k (5) deta hai.
    """
    def __init__(self, candidate_k: int = CANDIDATE_K, top_k: int = TOP_K):
        self.candidate_k = candidate_k
        self.top_k = top_k

    def invoke(self, query: str) -> list[str]:
        # Step 1: Candidate retrieval via hybrid search
        candidates = retrieve_candidates(query, limit=self.candidate_k)
        if not candidates:
            return []

        # Step 2: Cross-Encoder reranking
        top_chunks = rerank(query=query, candidates=candidates, top_k=self.top_k)

        # Content extract karein
        return [c.get("content") or c.get("chunk_text", "") for c in top_chunks]


# ── 1. LOAD the golden set ────────────────────────────────────────────────────
with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
    goldens = json.load(f)


# ── 2. RUN THE RETRIEVER with Reranker on each question ───────────────────────
retriever = RerankingRetriever()

test_cases = []

for g in goldens:
    query = g.get("query") or g.get("input")
    ideal_answer = g.get("ideal_answer") or g.get("expected_output")

    # Retriever + Reranker run ho raha hai (Generator/LLM answer nahi banayega)
    retrieval_context = retriever.invoke(query)

    test_cases.append(
        LLMTestCase(
            input=query,
            expected_output=ideal_answer,
            retrieval_context=retrieval_context,
            actual_output="(generator not evaluated in this run)",
        )
    )


# ── 3. THE METRICS ────────────────────────────────────────────────────────────
# Contextual Recall: Kya zaroori context chunks me shamil tha?
# Contextual Precision: Kya relevant context top ranks par aya (Reranker ka test)?
metrics = [
    ContextualRecallMetric(threshold=THRESHOLD, model=JUDGE_MODEL, include_reason=True,async_mode=False),
    ContextualPrecisionMetric(threshold=THRESHOLD, model=JUDGE_MODEL, include_reason=True,async_mode=False),
]


# ── 4. EVALUATE ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"Running evaluation with Reranker on {len(test_cases)} test cases...")

    evaluate(
        test_cases=test_cases,
        metrics=metrics,
        async_config=AsyncConfig(
        run_async=True,
        max_concurrent=1,
        throttle_value=15,
    ),

    hyperparameters={
        "retriever": "reranked",
        "embedding_model": settings.embedding_model,
        "reranker_model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "candidate_k": CANDIDATE_K,
        "top_k": TOP_K,
        "judge_model": JUDGE_MODEL,
        "golden_set": str(GOLDEN_PATH),
        },
    )
