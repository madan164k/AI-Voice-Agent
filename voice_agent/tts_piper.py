import asyncio
from pathlib import Path
from typing import Optional

from livekit.agents import tts, utils
from livekit.agents.types import APIConnectOptions, DEFAULT_API_CONNECT_OPTIONS


class PiperChunkedStream(tts.ChunkedStream):
    """Streams synthesized PCM audio frames from Piper TTS to LiveKit."""

    def __init__(
        self,
        *,
        tts: tts.TTS,
        input_text: str,
        voice,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
    ) -> None:
        super().__init__(tts=tts, input_text=input_text, conn_options=conn_options)
        self._voice = voice

    async def run(self, output_emitter: tts.AudioEmitter) -> None:
        text = self._input_text.strip()
        if not text:
            return

        def synthesize():
            # synthesize_stream_raw yields 16-bit signed PCM mono audio bytes
            return list(self._voice.synthesize_stream_raw(text))

        raw_chunks = await asyncio.to_thread(synthesize)

        audio_bstream = utils.audio.AudioByteStream(
            sample_rate=self._voice.config.sample_rate,
            num_channels=1,
        )

        for chunk in raw_chunks:
            for frame in audio_bstream.write(chunk):
                output_emitter.push(frame)

        for frame in audio_bstream.flush():
            output_emitter.push(frame)


class PiperTTS(tts.TTS):
    """Local Text-to-Speech engine using Piper ONNX models."""

    def __init__(
        self,
        *,
        model_path: str,
        config_path: Optional[str] = None,
    ) -> None:
        from piper import PiperVoice

        model_p = Path(model_path)
        if not model_p.exists():
            raise FileNotFoundError(
                f"Piper voice model not found at '{model_path}'. "
                f"Please run `python download_models.py` or check your model path configuration."
            )

        cfg_p = Path(config_path) if config_path else Path(str(model_p) + ".json")
        if not cfg_p.exists():
            alt_cfg = model_p.with_suffix(".onnx.json")
            if alt_cfg.exists():
                cfg_p = alt_cfg

        self._voice = PiperVoice.load(
            str(model_p),
            config_path=str(cfg_p) if cfg_p.exists() else None,
        )

        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False),
            sample_rate=self._voice.config.sample_rate,
            num_channels=1,
        )

    def synthesize(
        self,
        text: str,
        *,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
    ) -> tts.ChunkedStream:
        return PiperChunkedStream(
            tts=self,
            input_text=text,
            voice=self._voice,
            conn_options=conn_options,
        )
