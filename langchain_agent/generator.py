import logging
from typing import List

from langchain_agent.llm import get_chat_llm

logger = logging.getLogger("generator")

DEFAULT_SYSTEM_PROMPT = (
    "You are the Model Context Protocol (MCP) technical assistant.\n"
    "Answer the user's question accurately using ONLY the provided documentation context.\n"
    "Keep your answer concise (2-3 spoken sentences), explaining concepts conversationally."
)


def build_context(retrieved_chunks: List[dict]) -> str:
    """Format retrieved documentation chunks into clear reference context for the model."""
    if not retrieved_chunks:
        return ""

    parts = []
    for idx, chunk in enumerate(retrieved_chunks, 1):
        breadcrumb = chunk.get("breadcrumb", "")
        header = f"[Source {idx} - {breadcrumb}]" if breadcrumb else f"[Source {idx}]"
        text = chunk.get("chunk_text") or chunk.get("content", "")
        parts.append(f"{header}\n{text}")

    return "\n\n---\n\n".join(parts)


def generate_answer(
    query: str,
    context: str,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    temperature: float = 0.1,
) -> str:
    """Generate conversational answer from context using configured LLM."""
    if not context.strip():
        return (
            "I could not find specific details about that in the MCP documentation. "
            "Could you clarify if you're asking about tools, resources, prompts, or transports?"
        )

    llm = get_chat_llm(temperature=temperature)
    messages = [
        ("system", system_prompt),
        ("user", f"Documentation:\n{context}\n\nQuestion: {query}"),
    ]

    try:
        response = llm.invoke(messages)
        return str(response.content)
    except Exception as exc:
        logger.error("Answer generation failed: %s", exc)
        return "I encountered an error while generating the answer. Please try again."


if __name__ == "__main__":
    print("--- Evaluating Generator ---")
    mock_ctx = (
        "[Source 1 - Architecture > Tools]\n"
        "Tools in Model Context Protocol enable servers to expose executable functions to models."
    )
    mock_query = "What is an MCP tool?"
    print(f"Query: {mock_query}")
    print(f"Context:\n{mock_ctx}\n")
    ans = generate_answer(mock_query, mock_ctx)
    print("Generated Answer:\n", ans)
