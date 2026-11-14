from typing import Any
from langchain_agent.tools import get_mcp_agent, search_mcp_docs

__all__ = ["mcp_agent", "get_mcp_agent", "search_mcp_docs"]


def __getattr__(name: str) -> Any:
    if name == "mcp_agent":
        return get_mcp_agent()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
