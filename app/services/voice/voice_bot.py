from typing import Any

from fastapi import WebSocket
from loguru import logger
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import TextFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.services.openai.tts import OpenAITTSService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.utils.text.markdown_text_filter import MarkdownTextFilter
from pipecat_flows import FlowManager
import asyncio
import json

from app.core.config import settings
from app.services.voice.flows.customer_service import create_initial_node
from app.services.voice.flows.intelligence import (
    analyze_sentiment_func,
    detect_intent_func,
    evaluate_agent_performance_func,
    identify_topics_func,
)
from app.services.voice.llm_factory import create_llm
from app.services.voice.serializers.basic_audio import BasicAudioFrameSerializer


class TranscriptProcessor(FrameProcessor):
    """Captures and sends transcripts to the client."""

    def __init__(self, websocket: WebSocket):
        super().__init__()
        self._websocket = websocket

    async def process_frame(self, frame, direction: FrameDirection):
        await super().process_frame(frame, direction)

        # Capture user transcripts from STT
        if isinstance(frame, TextFrame) and direction == FrameDirection.DOWNSTREAM:
            try:
                await self._websocket.send_json({"type": "transcript", "role": "user", "text": frame.text})
            except Exception as e:
                logger.error(f"Error sending transcript: {e}")

        # Pass frame through
        await self.push_frame(frame, direction)


async def create_voice_bot(websocket: WebSocket) -> Any:
    """Spin up the Pipecat voice pipeline for a FastAPI WebSocket."""
    if not settings.VOICE_ENABLED:
        logger.warning("Voice mode requested but VOICE_ENABLED is False")
        await websocket.send_json({"type": "error", "message": "Voice mode disabled on server"})
        await websocket.close(code=1013)
        return None

    if not settings.DEEPGRAM_API_KEY:
        raise RuntimeError("Voice mode requires DEEPGRAM_API_KEY for STT")

    logger.info("Initializing voice bot services")

    stt = DeepgramSTTService(api_key=settings.DEEPGRAM_API_KEY)

    if not settings.OPENAI_API_KEY:
        raise RuntimeError("Voice mode with OpenAI TTS requires OPENAI_API_KEY")

    tts = OpenAITTSService(
        api_key=settings.OPENAI_API_KEY,
        model="gpt-4o-mini-tts",
        voice="alloy",
    )

    llm = create_llm()

    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            add_wav_header=True,
            vad_analyzer=SileroVADAnalyzer(),
            serializer=BasicAudioFrameSerializer(sample_rate=16000, num_channels=1),
        ),
    )

    context = LLMContext()
    context_aggregator = LLMContextAggregatorPair(context)

    transcript_processor = TranscriptProcessor(websocket)

    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            transcript_processor,
            context_aggregator.user(),
            llm,
            tts,
            transport.output(),
            context_aggregator.assistant(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            allow_interruptions=True,
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
    )

    flow_manager = FlowManager(
        task=task,
        llm=llm,
        context_aggregator=context_aggregator,
        transport=transport,
        global_functions=[
            analyze_sentiment_func,
            detect_intent_func,
            identify_topics_func,
            evaluate_agent_performance_func,
        ],
    )

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport_obj, client):  # pragma: no cover - runtime callback
        logger.info("Voice client connected, initializing flow")
        await flow_manager.initialize(create_initial_node())

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport_obj, client):  # pragma: no cover - runtime callback
        logger.info("Voice client disconnected")
        await task.cancel()

    runner = PipelineRunner()
    logger.info("Starting voice pipeline")
    await runner.run(task)

    return task
