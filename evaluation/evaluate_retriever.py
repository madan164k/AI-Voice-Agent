# evaluation/evaluate_retriever.py
"""Retriever evaluation using core deterministic metrics:
Hit@k, Recall@k, Precision@k, and MRR@k.

Usage:
    # 1. Run baseline hybrid retrieval evaluation
    python -m evaluation.evaluate_retriever

    # 2. Run with Cross-Encoder reranker
    python -m evaluation.evaluate_retriever --rerank

    # 3. Compare Baseline vs Reranker side-by-side
    python -m evaluation.evaluate_retriever --compare

    # 4. Custom golden file or query limit
    python -m evaluation.evaluate_retriever --golden goldens/retriever_goldens.json --limit 10
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path
from statistics import mean
from typing import Any

# Ensure project root is in sys.path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

logger = logging.getLogger("retriever_eval")

DEFAULT_GOLDEN = ROOT / "goldens" / "retriever_goldens.json"
RESULTS_DIR = ROOT / "evaluation" / "results"
KS = (3, 5, 10)
TOKEN_FALLBACK = 0.85  # Token overlap threshold for OCR/noise tolerance


# ── Retriever Wrapper ─────────────────────────────────────────────────────────
class SimpleRetriever:
    """Wrapper that returns ranked chunk texts without calling the LLM generator."""

    def __init__(self, top_k: int = 5, use_rerank: bool = False, pool_factor: int = 3) -> None:
        from langchain_agent.reranker import rerank
        from langchain_agent.retriever import retrieve_candidates

        self._retrieve = retrieve_candidates
        self._rerank = rerank
        self.top_k = top_k
        self.use_rerank = use_rerank
        self.pool_factor = pool_factor

    def invoke(self, query: str, k: int | None = None) -> list[str]:
        target_k = k or self.top_k
        limit = target_k * self.pool_factor if self.use_rerank else target_k
        candidates = self._retrieve(query, limit=limit)

        if self.use_rerank and candidates:
            candidates = self._rerank(query=query, candidates=candidates, top_k=target_k)
        else:
            candidates = candidates[:target_k]

        texts = [(c.get("content") or c.get("chunk_text") or "") for c in candidates]
        return [t.strip() for t in texts if t and t.strip()]


# ── Text Matching & Metrics ───────────────────────────────────────────────────
def _norm(text: str) -> str:
    text = text.lower().replace("•", " ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s/.\-']", " ", text)).strip()


def snippet_in_chunk(snippet: str, chunk: str) -> bool:
    """Check if relevant snippet is contained in chunk (exact or high token-overlap)."""
    s, c = _norm(snippet), _norm(chunk)
    if not s or not c:
        return False
    if s in c:
        return True
    s_tokens = set(s.split())
    if not s_tokens:
        return False
    return len(s_tokens & set(c.split())) / len(s_tokens) >= TOKEN_FALLBACK


def metrics_at_k(chunks: list[str], snippets: list[str], k: int) -> dict[str, float]:
    """Calculate Hit@k, Recall@k, Precision@k, and MRR@k."""
    top = chunks[:k]
    if not top or not snippets:
        return {"hit": 0.0, "recall": 0.0, "precision": 0.0, "mrr": 0.0}

    rel_flags = [any(snippet_in_chunk(s, c) for s in snippets) for c in top]
    covered = [any(snippet_in_chunk(s, c) for c in top) for s in snippets]
    first_rank = next((i for i, f in enumerate(rel_flags, 1) if f), None)

    return {
        "hit": 1.0 if any(rel_flags) else 0.0,
        "recall": sum(covered) / len(snippets),
        "precision": sum(rel_flags) / len(top),
        "mrr": 1.0 / first_rank if first_rank else 0.0,
    }


def load_goldens(path: str | Path, limit: int | None = None) -> list[dict[str, Any]]:
    """Load golden dataset supporting both retriever_goldens and golden_dataset formats."""
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        fallback = ROOT / "evaluation" / "golden_dataset.json"
        if fallback.exists():
            p = fallback

    data = json.loads(p.read_text(encoding="utf-8"))
    return data[:limit] if limit else data


def run_evaluation(retriever: SimpleRetriever, goldens: list[dict[str, Any]]) -> dict[str, Any]:
    """Run retrieval evaluation over all golden questions for KS."""
    per_query: list[dict[str, Any]] = []

    for g in goldens:
        query = g.get("query") or g.get("input", "")
        snippets = g.get("relevant_context") or g.get("context", [])
        if not query or not snippets:
            continue

        chunks = retriever.invoke(query, k=max(KS))
        qid = g.get("id") or query[:35]
        query_res = {"id": qid, "query": query}
        for k in KS:
            query_res[f"@{k}"] = metrics_at_k(chunks, snippets, k)
        per_query.append(query_res)

    summary = {}
    if per_query:
        for k in KS:
            summary[f"@{k}"] = {
                m: round(mean(q[f"@{k}"][m] for q in per_query), 4)
                for m in ("hit", "recall", "precision", "mrr")
            }

    return {"summary": summary, "per_query": per_query}


# ── Comparison & Console Tables ───────────────────────────────────────────────
def compare(base: dict[str, Any], rr: dict[str, Any]) -> dict[str, Any]:
    """Calculate metric deltas and query-level MRR movement between baseline and reranker."""
    ks = [f"@{k}" for k in KS]
    deltas = {
        k: {m: round(rr["summary"][k][m] - base["summary"][k][m], 4) for m in ("hit", "recall", "precision", "mrr")}
        for k in ks if k in base["summary"] and k in rr["summary"]
    }

    mid_k = f"@{KS[1]}" if len(KS) > 1 and f"@{KS[1]}" in base["summary"] else ks[0]
    improved, worsened, same = [], [], []

    for b, r in zip(base["per_query"], rr["per_query"]):
        d = r[mid_k]["mrr"] - b[mid_k]["mrr"]
        qid = b["id"]
        (improved if d > 0 else worsened if d < 0 else same).append(qid)

    return {
        "baseline": base["summary"],
        "rerank": rr["summary"],
        "delta_rerank_minus_baseline": deltas,
        "mrr_movement": {"improved": improved, "worsened": worsened, "unchanged": same},
    }


def print_summary_table(summary: dict[str, dict[str, float]], title: str = "Retriever Evaluation") -> None:
    print(f"\n{'=' * 50}")
    print(f" {title}")
    print(f"{'=' * 50}")
    print(f"{'k':<6}{'Hit@k':<11}{'Recall@k':<12}{'Precision@k':<13}{'MRR@k':<10}")
    print(f"{'-' * 50}")
    for k, metrics in summary.items():
        print(
            f"{k:<6}"
            f"{metrics.get('hit', 0.0):<11.4f}"
            f"{metrics.get('recall', 0.0):<12.4f}"
            f"{metrics.get('precision', 0.0):<13.4f}"
            f"{metrics.get('mrr', 0.0):<10.4f}"
        )
    print(f"{'=' * 50}\n")


def print_compare_table(cmp: dict[str, Any]) -> None:
    print(f"\n{'=' * 58}")
    print(" Retriever Comparison: Baseline (Hybrid) vs Rerank")
    print(f"{'=' * 58}")
    print(f"{'k':<6}{'Metric':<12}{'Baseline':>10}{'Rerank':>10}{'Delta':>12}")
    print(f"{'-' * 58}")
    for k, metrics in cmp["baseline"].items():
        for m, base_val in metrics.items():
            rr_val = cmp["rerank"][k][m]
            delta = cmp["delta_rerank_minus_baseline"][k][m]
            sign = "+" if delta > 0 else ""
            print(f"{k:<6}{m:<12}{base_val:>10.4f}{rr_val:>10.4f}{f'{sign}{delta:.4f}':>12}")
        print(f"{'-' * 58}")
    mv = cmp.get("mrr_movement", {})
    if mv:
        print(
            f"MRR Per-Query Movement -> Improved: {len(mv.get('improved', []))} | "
            f"Worsened: {len(mv.get('worsened', []))} | "
            f"Unchanged: {len(mv.get('unchanged', []))}"
        )
    print(f"{'=' * 58}\n")


# ── Main Entrypoint ───────────────────────────────────────────────────────────
def main() -> None:
    from config import settings

    parser = argparse.ArgumentParser(description="Evaluate Retriever using Hit@k, Recall@k, Precision@k, MRR@k")
    parser.add_argument("--golden", default=str(DEFAULT_GOLDEN), help="Path to golden dataset JSON")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of queries to evaluate")
    parser.add_argument("--rerank", action="store_true", help="Use Cross-Encoder reranker")
    parser.add_argument("--compare", action="store_true", help="Compare Baseline vs Reranker side-by-side")
    parser.add_argument("--tag", default="baseline", help="Tag for output results filename")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

    goldens = load_goldens(args.golden, args.limit)
    logger.info("Loaded %d golden test cases from %s", len(goldens), args.golden)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.compare:
        logger.info("Running Baseline (Hybrid search) evaluation...")
        base_retriever = SimpleRetriever(top_k=settings.top_k, use_rerank=False)
        base_res = run_evaluation(base_retriever, goldens)

        logger.info("Running Rerank evaluation...")
        rr_retriever = SimpleRetriever(top_k=settings.top_k, use_rerank=True)
        rr_res = run_evaluation(rr_retriever, goldens)

        cmp = compare(base_res, rr_res)
        out_path = RESULTS_DIR / f"retriever_compare_{args.tag}.json"
        out_path.write_text(
            json.dumps({"compare": cmp, "baseline": base_res, "rerank": rr_res}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print_compare_table(cmp)
        logger.info("Saved comparison results -> %s", out_path)
        return

    mode_name = "Reranker" if args.rerank else "Baseline (Hybrid)"
    logger.info("Running %s evaluation...", mode_name)
    retriever = SimpleRetriever(top_k=settings.top_k, use_rerank=args.rerank)
    result = run_evaluation(retriever, goldens)

    tag = "rerank" if args.rerank and args.tag == "baseline" else args.tag
    out_path = RESULTS_DIR / f"retriever_{tag}.json"
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print_summary_table(result["summary"], title=f"Retriever Evaluation ({mode_name})")
    logger.info("Saved detailed results -> %s", out_path)


if __name__ == "__main__":
    main()
