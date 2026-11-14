from langchain_google_genai import ChatGoogleGenerativeAI
from config import settings


def get_chat_llm(
    streaming: bool = False, temperature: float = 0.1
) -> ChatGoogleGenerativeAI:
    """Create the configured Gemini chat model."""
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured in .env.")

    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.gemini_api_key,
        temperature=temperature,
        streaming=streaming,
    )
