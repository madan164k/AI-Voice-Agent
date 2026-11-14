import json
import sys
from pathlib import Path

from dotenv import load_dotenv

# Project root
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Load environment before importing settings
load_dotenv(ROOT / ".env")

from deepeval import evaluate
from deepeval.metrics import (
    AnswerRelevancyMetric,
    FaithfulnessMetric,
    ContextualRelevancyMetric,
)
from deepeval.models import GeminiModel
from deepeval.test_case import LLMTestCase

from config import settings
from langchain_agent.rag_pipeline import run_pipeline


# Configuration
GOLDEN_PATH = ROOT / "goldens/faithfulness_dataset.json"
JUDGE_MODEL_NAME = "gemini-2.5-flash"
THRESHOLD = 0.7


def build_test_cases() -> list[LLMTestCase]:
    """Run the RAG pipeline and build DeepEval test cases."""

    if not GOLDEN_PATH.is_file():
        raise FileNotFoundError(
            f"Golden dataset not found: {GOLDEN_PATH}"
        )

    with GOLDEN_PATH.open("r", encoding="utf-8") as file:
        goldens = json.load(file)

    if not isinstance(goldens, list) or not goldens:
        raise ValueError("Golden dataset must be a non-empty list.")

    test_cases = []

    for index, item in enumerate(goldens):
        query = item.get("input") or item.get("query")

        if not query:
            raise ValueError(
                f"Missing input/query in golden case {index}"
            )

        # Execute the complete RAG pipeline
        result = run_pipeline(query)

        actual_output = result["answer"]

        retrieval_context = [
            chunk["content"]
            for chunk in result.get("chunks", [])
            if chunk.get("content")
        ]

        test_cases.append(
            LLMTestCase(
                input=query,
                actual_output=actual_output,
                retrieval_context=retrieval_context,
            )
        )

        print(
            f"[{index + 1}/{len(goldens)}] "
            f"Processed | Retrieved {len(retrieval_context)} chunks"
        )

    return test_cases


def main() -> None:
    print("\nStarting RAG Evaluation...\n")

    # Initialize Gemini judge
    judge = GeminiModel(
        model=JUDGE_MODEL_NAME,
        api_key=settings.gemini_api_key,
        temperature=0,
    )

    # Build test cases
    test_cases = build_test_cases()

    print(f"\nBuilt {len(test_cases)} test cases.")
    print("Running RAG Triad evaluation...\n")

    # RAG Triad metrics
    metrics = [
        AnswerRelevancyMetric(
            threshold=THRESHOLD,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        FaithfulnessMetric(
            threshold=THRESHOLD,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        ContextualRelevancyMetric(
            threshold=THRESHOLD,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
    ]

    # Evaluate once
    evaluate(
        test_cases=test_cases,
        metrics=metrics,
        print_results=True,
    )


if __name__ == "__main__":
    main()
