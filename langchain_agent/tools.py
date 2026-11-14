import logging
from typing import Any

from langchain.agents import create_agent
from langchain_core.tools import tool

from config import settings
from langchain_agent.llm import get_chat_llm
from langchain_agent.rag import build_context, get_embedder, get_qdrant, retrieve

logger = logging.getLogger("langchain_agent")

MCP_PRIMITIVES_KNOWLEDGE = {
    "tools": (
        "Tools in MCP are executable functions enabling an LLM to take actions, "
        "such as database operations or external API calls. Defined with a name, description, "
        "and JSON Schema arguments. Intended for state-changing operations and require user approval."
    ),
    "resources": (
        "Resources in MCP are read-only data sources like files, logs, database records, "
        "or API data providing context to models. Identified by URIs and support live update notifications."
    ),
    "prompts": (
        "Prompts in MCP are reusable server-defined templates surfaced to users as slash commands "
        "or guided workflows that accept arguments to construct context."
    ),
    "transports": (
        "MCP supports two primary transport mechanisms: Standard I/O (stdio) for local processes, "
        "and Server-Sent Events (SSE) over HTTP for remote servers."
    ),
    "sampling": (
        "Sampling enables an MCP server to request an LLM completion directly from the client host, "
        "providing recursive AI capabilities while keeping API keys centralized with the client."
    ),
    "roots": (
        "Roots define filesystem boundaries provided by the client, specifying directories "
        "the server is allowed to access."
    ),
    "lifecycle": (
        "Session lifecycle starts with an 'initialize' handshake negotiating protocol versions, "
        "followed by 'notifications/initialized' and normal message passing until clean termination."
    ),
}


@tool
def search_mcp_docs(query: str) -> str:
    """Search Model Context Protocol (MCP) documentation and specifications for details."""
    chunks = retrieve(query=query, top_k=settings.top_k)
    if not chunks:
        return "No specific documentation found for this query in the MCP knowledge base."
    return build_context(chunks)


@tool
def get_mcp_primitive_details(primitive_name: str) -> str:
    """Get specification details for an MCP primitive (tools, resources, prompts, transports, sampling, roots, lifecycle)."""
    key = primitive_name.lower().strip()
    for name, description in MCP_PRIMITIVES_KNOWLEDGE.items():
        if name in key or key in name:
            return f"MCP {name.capitalize()} Specification: {description}"

    available = ", ".join(MCP_PRIMITIVES_KNOWLEDGE.keys())
    return f"Primitive '{primitive_name}' not found. Available primitives: {available}."


@tool
def explain_protocol_architecture() -> str:
    """Explain the three-tier architecture of MCP: Host, Client, and Server roles and JSON-RPC 2.0 communication."""
    return (
        "MCP uses a three-component architecture:\n"
        "1. Host: User application (e.g., Claude Desktop, IDE, or AI agent).\n"
        "2. Client: Component within Host maintaining 1-to-1 connections with servers.\n"
        "3. Server: Lightweight process providing tools, resources, and prompts over stdio or SSE.\n"
        "Messages are formatted with JSON-RPC 2.0."
    )


@tool
def troubleshoot_mcp_issue(symptom: str) -> str:
    """Troubleshoot common MCP connection, stdio logging, JSON-RPC, or schema errors."""
    sym = symptom.lower()
    if any(k in sym for k in ("stdout", "disconnect", "crash", "closed")):
        return (
            "Stdio disconnect issue: On stdio transports, stdout is strictly reserved for "
            "JSON-RPC protocol messages. Direct all logs and debug prints to stderr, "
            "otherwise the client cannot parse messages."
        )
    if any(k in sym for k in ("schema", "validation", "type")):
        return (
            "Tool validation issue: Ensure tool inputSchema is an 'object' type with 'properties' "
            "and all mandatory parameters listed in 'required'."
        )
    if any(k in sym for k in ("sse", "cors", "network")):
        return (
            "SSE transport issue: Verify the endpoint serves 'text/event-stream' content-type, "
            "keeps the HTTP connection open, and includes CORS headers for browser clients."
        )
    return (
        "Check that initialize completed successfully, protocol versions match between client "
        "and server, and check stderr output for unhandled exceptions."
    )


MCP_QA_SYSTEM_PROMPT = (
    "You are the Model Context Protocol (MCP) voice assistant.\n"
    "Explain concepts conversationally and directly in 2 to 3 spoken sentences.\n"
    "Pronounce 'MCP' as 'M-C-P', 'JSON-RPC' as 'J-son R-P-C', 'SSE' as 'Server-Sent Events', "
    "and 'stdio' as 'standard I-O'.\n"
    "Do not recite raw code brackets or JSON schemas line by line."
)

ALL_TOOLS = [
    search_mcp_docs,
    get_mcp_primitive_details,
    explain_protocol_architecture,
    troubleshoot_mcp_issue,
]

_agent_instance = None


def get_mcp_agent():
    """Lazily instantiate the LangChain agent."""
    global _agent_instance
    if _agent_instance is None:
        llm = get_chat_llm(temperature=0.0)
        _agent_instance = create_agent(model=llm, tools=ALL_TOOLS, system_prompt=MCP_QA_SYSTEM_PROMPT)
    return _agent_instance


# Module attribute proxy for backwards compatibility 
def __getattr__(name: str) -> Any:
    if name == "mcp_agent":
        return get_mcp_agent()
    if name == "embedder":
        return get_embedder()
    if name == "qdrant":
        return get_qdrant()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
