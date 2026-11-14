import asyncio
import io
import wave
from typing import Optional

from livekit.agents import stt, utils
from livekit.agents.utils import AudioBuffer
from livekit.plugins import silero


class WhisperSTT(stt.STT):
    """Local Speech-to-Text adapter powered by Faster-Whisper."""

    def __init__(
        self,
        *,
        model_size_or_path: str = "tiny",
        device: str = "cpu",
        compute_type: str = "int8",
        language: Optional[str] = "en",
    ) -> None:
        super().__init__(
            capabilities=stt.STTCapabilities(streaming=False, interim_results=False)
        )
        self._model_size_or_path = model_size_or_path
        self._device = device
        self._compute_type = compute_type
        self._language = language
        self._model = None

    def ensure_model(self):
        if self._model is None:
            try:
                import av
                if hasattr(av, "open"):
                    orig = av.open

                    def safe_open(*args, **kwargs):
                        kwargs.pop("metadata_errors", None)
                        return orig(*args, **kwargs)

                    av.open = safe_open
                    if hasattr(av, "container") and hasattr(av.container, "open"):
                        av.container.open = safe_open
            except Exception:
                pass

            from faster_whisper import WhisperModel
            self._model = WhisperModel(
                self._model_size_or_path,
                device=self._device,
                compute_type=self._compute_type,
            )
        return self._model

    async def _recognize_impl(
        self,
        buffer: AudioBuffer,
        *,
        language: Optional[str] = None,
        conn_options=None,
    ) -> stt.SpeechEvent:
        merged_frame = utils.merge_frames(buffer)
        if not merged_frame or not merged_frame.data:
            return stt.SpeechEvent(
                type=stt.SpeechEventType.FINAL_TRANSCRIPT,
                alternatives=[stt.SpeechData(text="", language=language or self._language or "en")],
            )

        io_buffer = io.BytesIO()
        with wave.open(io_buffer, "wb") as wav_file:
            wav_file.setnchannels(merged_frame.num_channels)
            wav_file.setsampwidth(2)  # 16-bit PCM
            wav_file.setframerate(merged_frame.sample_rate)
            wav_file.writeframes(merged_frame.data)

        io_buffer.seek(0)
        target_lang = language or self._language
        lang_arg = target_lang if target_lang and target_lang.lower() not in ("multi", "auto") else None
        model = self.ensure_model()

        def transcribe():
            segments, info = model.transcribe(io_buffer, language=lang_arg, beam_size=1)
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return text, info.language

        transcription, detected_lang = await asyncio.to_thread(transcribe)

        return stt.SpeechEvent(
            type=stt.SpeechEventType.FINAL_TRANSCRIPT,
            alternatives=[
                stt.SpeechData(
                    text=transcription,
                    language=detected_lang or target_lang or "en",
                )
            ],
        )


def create_whisper_stt(
    model_size: str = "tiny",
    device: str = "cpu",
    compute_type: str = "int8",
    language: str = "en",
) -> stt.STT:
    base_stt = WhisperSTT(
        model_size_or_path=model_size,
        device=device,
        compute_type=compute_type,
        language=language,
    )
    return stt.StreamAdapter(stt=base_stt, vad=silero.VAD.load())
