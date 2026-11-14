import logging

from dotenv import load_dotenv

load_dotenv()

from langchain_core.messages import ToolMessage
from livekit import agents
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobProcess,
    TurnHandlingOptions,
    inference,
)
from livekit.plugins import langchain as lk_langchain
from livekit.plugins import silero

from config import settings
from langchain_agent import mcp_agent

logger = logging.getLogger("voice_agent")

GREETING = (
    "Greet the user as the Model Context Protocol assistant and ask what questions "
    "they have about MCP architecture, tools, resources, or transports."
)


def is_tool_output(item: object) -> bool:
    """Check if stream item contains a ToolMessage to prevent TTS from speaking raw tool output."""
    if isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], str):
        item = item[1]
    msg = item[0] if isinstance(item, tuple) else item
    return isinstance(msg, ToolMessage)


class SpeechOnlyGraph:
    """Wrapper around LangGraph agent to filter out internal tool return payloads from speech."""

    def __init__(self, graph: object) -> None:
        self._graph = graph

    async def astream(self, *args: object, **kwargs: object):
        async for item in self._graph.astream(*args, **kwargs):
            if not is_tool_output(item):
                yield item

    def __getattr__(self, name: str) -> object:
        return getattr(self._graph, name)


class MCPAgent(Agent):
    """Voice agent using LangChain/LangGraph MCP assistant as its intelligence."""

    def __init__(self) -> None:
        super().__init__(
            instructions="You are the Model Context Protocol (MCP) technical QA voice assistant.",
            llm=lk_langchain.LLMAdapter(graph=SpeechOnlyGraph(mcp_agent)),
        )


def build_stt():
    if settings.stt_provider.lower() == "whisper":
        from voice_agent.stt_whisper import create_whisper_stt

        logger.info("Initializing Whisper STT (%s, %s)", settings.whisper_model, settings.whisper_device)
        return create_whisper_stt(
            model_size=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
            language=settings.stt_language,
        )
    logger.info("Using cloud STT (%s)", settings.stt_model)
    return inference.STT(model=settings.stt_model, language=settings.stt_language)


def build_tts():
    if settings.tts_provider.lower() == "piper":
        from voice_agent.tts_piper import PiperTTS

        logger.info("Initializing Piper TTS (%s)", settings.piper_model_path)
        return PiperTTS(
            model_path=settings.piper_model_path,
            config_path=settings.piper_config_path,
        )
    logger.info("Using cloud TTS (%s, voice=%s)", settings.tts_model, settings.tts_voice)
    return inference.TTS(model=settings.tts_model, voice=settings.tts_voice)


server = AgentServer()


def prewarm(proc: JobProcess) -> None:
    """Preload VAD weights once per worker process."""
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def entrypoint(ctx: agents.JobContext) -> None:
    session = AgentSession(
        stt=build_stt(),
        tts=build_tts(),
        vad=ctx.proc.userdata.get("vad") or silero.VAD.load(),
        turn_handling=TurnHandlingOptions(
            turn_detection="vad",
            endpointing={"mode": "fixed", "min_delay": 0.5, "max_delay": 6.0},
        ),
    )
    await session.start(agent=MCPAgent(), room=ctx.room)
    await session.generate_reply(user_input=GREETING)


if __name__ == "__main__": 
    agents.cli.run_app(server)
