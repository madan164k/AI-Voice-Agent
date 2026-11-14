import json
import sys
from pathlib import Path
from dotenv import load_dotenv

from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import FaithfulnessMetric, AnswerRelevancyMetric
from deepeval.models import GeminiModel
# Project setup
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config import settings
from langchain_agent.generator import generate_answer

load_dotenv(ROOT / ".env")

# ── Config ────────────────────────────────────────────────────────────────────
GOLDEN_PATH = ROOT / "D:\\AI Voice Agent\\goldens\\generate_goldens.json"
JUDGE_MODEL = GeminiModel(
    model="gemini-2.5-flash",
    api_key=settings.gemini_api_key,
    temperature=0,
)   
THRESHOLD = 0.7


# ── Helper: Generator wrapper ─────────────────────────────────────────────────
def generate(query: str, context: list[str] | str) -> str:
    """Passes query and formatted golden context directly to LLM generator."""
    if isinstance(context, list):
        context_str = "\n\n".join(context)
    else:
        context_str = str(context)
    return generate_answer(query=query, context=context_str)


# ── 1. LOAD the golden set ──────────────────────────────────────────────
with open(GOLDEN_PATH, "r", encoding="utf-8") as f:
    goldens = json.load(f)


# ── 2. RUN THE GENERATOR on the GOLDEN context (Isolation) ───────────────────
test_cases = []

for g in goldens:
    query = g.get("query") or g.get("input")
    context = g.get("ideal_context") or g.get("context", [])

    answer = generate(query, context)

    test_cases.append(
        LLMTestCase(
            input=query,
            actual_output=answer,      
            retrieval_context=context if isinstance(context, list) else [context],  
        )
    )


# ── 3. THE METRICS ────────────────────────────────────────────────────────────
metrics = [
    FaithfulnessMetric(
        threshold=THRESHOLD,
        model=JUDGE_MODEL,
        include_reason=True,  
    ),
    AnswerRelevancyMetric(
        threshold=THRESHOLD,
        model=JUDGE_MODEL,
        include_reason=True,  
    ),
]


# ── 4. EVALUATE ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"Running Generator Evaluation (in isolation) on {len(test_cases)} test cases...")

    evaluate(
        test_cases=test_cases,
        metrics=metrics,
        hyperparameters={
            "component": "generator_isolated",
            "llm_provider": settings.llm_provider,
            "llm_model": settings.gemini_model if settings.llm_provider == "gemini" else settings.groq_model,
            "temperature": 0.1,
            "judge_model": JUDGE_MODEL,
            "golden_set": str(GOLDEN_PATH),
        },
    )