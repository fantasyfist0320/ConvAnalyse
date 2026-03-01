import json
from typing import Optional

from pipecat.frames.frames import (
    CancelFrame,
    EndFrame,
    Frame,
    InputAudioRawFrame,
    TextFrame,
    OutputAudioRawFrame,
    OutputTransportMessageFrame,
    OutputTransportMessageUrgentFrame,
    StartFrame,
)
from pipecat.serializers.base_serializer import FrameSerializer, FrameSerializerType


class BasicAudioFrameSerializer(FrameSerializer):
    """Minimal serializer that treats incoming bytes as raw audio frames."""

    def __init__(self, sample_rate: int = 16000, num_channels: int = 1):
        self.sample_rate = sample_rate
        self.num_channels = num_channels

    @property
    def type(self) -> FrameSerializerType:
        return FrameSerializerType.BINARY

    async def setup(self, frame: StartFrame):  # pragma: no cover - runtime hook
        return None

    async def serialize(self, frame: Frame) -> Optional[bytes | str]:
        if isinstance(frame, OutputAudioRawFrame):
            return frame.audio

        if isinstance(frame, (OutputTransportMessageFrame, OutputTransportMessageUrgentFrame)):
            return json.dumps({"type": "message", "text": frame.message})

        if isinstance(frame, (StartFrame, EndFrame, CancelFrame)):
            return None

        return None

    async def deserialize(self, data: bytes | str) -> Optional[Frame]:
        if isinstance(data, (bytes, bytearray)):
            return InputAudioRawFrame(audio=bytes(data), sample_rate=self.sample_rate, num_channels=self.num_channels)

        if isinstance(data, str):
            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                return None

            text = payload.get("text")
            if text:
                return TextFrame(text)

        return None