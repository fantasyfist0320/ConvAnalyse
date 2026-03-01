from typing import Dict, List

from loguru import logger
from pipecat_flows import FlowArgs, FlowManager, FlowResult, FlowsFunctionSchema
import asyncio


class SentimentAnalysisResult(FlowResult):
    """Result of sentiment analysis."""

    sentiment: str
    confidence: float
    emotions: List[str]


class IntentRecognitionResult(FlowResult):
    """Result of intent detection."""

    intent: str
    confidence: float
    category: str


class TopicModelingResult(FlowResult):
    """Result of topic identification."""

    topics: List[str]
    recurring_themes: List[str]


class AgentPerformanceResult(FlowResult):
    """Result of agent performance evaluation."""

    performance_score: float
    strengths: List[str]
    improvement_areas: List[str]
    recommendations: List[str]


async def analyze_sentiment(args: FlowArgs, flow_manager: FlowManager) -> tuple[SentimentAnalysisResult, None]:
    conversation_text = args.get("text", "")

    if "messages" not in flow_manager.state:
        flow_manager.state["messages"] = []
    flow_manager.state["messages"].append({"role": "customer", "text": conversation_text, "type": "sentiment_analysis"})

    logger.info(f"Analyzing sentiment for: {conversation_text[:100]}...")

    result = SentimentAnalysisResult(sentiment="neutral", confidence=0.85, emotions=["inquiry", "concern"])

    if "sentiment_history" not in flow_manager.state:
        flow_manager.state["sentiment_history"] = []
    flow_manager.state["sentiment_history"].append(result.model_dump())

    # Send analytics to client asynchronously (non-blocking)
    try:
        if hasattr(flow_manager, "transport") and hasattr(flow_manager.transport, "_websocket"):
            websocket = flow_manager.transport._websocket
            asyncio.create_task(
                websocket.send_json(
                    {"type": "sentiment", "sentiment": result.sentiment, "confidence": result.confidence, "emotions": result.emotions}
                )
            )
    except Exception as e:
        logger.debug(f"Could not send sentiment analytics: {e}")

    return result, None


async def detect_intent(args: FlowArgs, flow_manager: FlowManager) -> tuple[IntentRecognitionResult, None]:
    conversation_text = args.get("text", "")

    logger.info(f"Detecting intent for: {conversation_text[:100]}...")

    if "messages" not in flow_manager.state:
        flow_manager.state["messages"] = []
    flow_manager.state["messages"].append({"role": "customer", "text": conversation_text, "type": "intent_recognition"})

    result = IntentRecognitionResult(intent="seeking_information", confidence=0.90, category="inquiry")

    if "intent_history" not in flow_manager.state:
        flow_manager.state["intent_history"] = []
    flow_manager.state["intent_history"].append(result.model_dump())

    # Send analytics asynchronously
    try:
        if hasattr(flow_manager, "transport") and hasattr(flow_manager.transport, "_websocket"):
            websocket = flow_manager.transport._websocket
            asyncio.create_task(websocket.send_json({"type": "intent", "intent": result.intent, "confidence": result.confidence, "category": result.category}))
    except Exception as e:
        logger.debug(f"Could not send intent analytics: {e}")

    return result, None


async def identify_topics(args: FlowArgs, flow_manager: FlowManager) -> tuple[TopicModelingResult, None]:
    conversation_text = args.get("text", "")

    logger.info(f"Identifying topics in: {conversation_text[:100]}...")

    if "messages" not in flow_manager.state:
        flow_manager.state["messages"] = []
    flow_manager.state["messages"].append({"role": "customer", "text": conversation_text, "type": "topic_modeling"})

    result = TopicModelingResult(topics=["customer_service", "product_inquiry"], recurring_themes=["order_tracking", "delivery_status"])

    if "topic_history" not in flow_manager.state:
        flow_manager.state["topic_history"] = []
    flow_manager.state["topic_history"].append(result.model_dump())

    # Send analytics asynchronously
    try:
        if hasattr(flow_manager, "transport") and hasattr(flow_manager.transport, "_websocket"):
            websocket = flow_manager.transport._websocket
            asyncio.create_task(websocket.send_json({"type": "topics", "topics": result.topics, "recurring_themes": result.recurring_themes}))
    except Exception as e:
        logger.debug(f"Could not send topics analytics: {e}")

    return result, None


async def evaluate_agent_performance(args: FlowArgs, flow_manager: FlowManager) -> tuple[AgentPerformanceResult, None]:
    agent_response = args.get("response", "")

    logger.info("Evaluating agent performance...")

    if "messages" not in flow_manager.state:
        flow_manager.state["messages"] = []
    flow_manager.state["messages"].append({"role": "agent", "text": agent_response, "type": "performance_evaluation"})

    result = AgentPerformanceResult(
        performance_score=8.5,
        strengths=["Clear communication", "Empathetic tone", "Quick response"],
        improvement_areas=["Could provide more specific details"],
        recommendations=["Offer proactive solutions", "Ask clarifying questions earlier"],
    )

    if "performance_history" not in flow_manager.state:
        flow_manager.state["performance_history"] = []
    flow_manager.state["performance_history"].append(result.model_dump())

    return result, None


analyze_sentiment_func = FlowsFunctionSchema(
    name="analyze_sentiment",
    handler=analyze_sentiment,
    description=(
        "Analyze the sentiment and emotions in the customer's message. Use this to detect customer emotions (positive, "
        "negative, neutral, frustrated, satisfied) throughout the conversation."
    ),
    properties={
        "text": {
            "type": "string",
            "description": "The customer's message text to analyze",
        }
    },
    required=["text"],
)

detect_intent_func = FlowsFunctionSchema(
    name="detect_intent",
    handler=detect_intent,
    description=(
        "Detect the underlying intent of the customer's query. Use this to understand what the customer is trying to "
        "accomplish (inquiry, complaint, request, feedback, etc.)."
    ),
    properties={
        "text": {
            "type": "string",
            "description": "The customer's message text to analyze",
        }
    },
    required=["text"],
)

identify_topics_func = FlowsFunctionSchema(
    name="identify_topics",
    handler=identify_topics,
    description="Identify topics and recurring themes in the conversation. Use this to discover patterns, common issues, and trending topics.",
    properties={
        "text": {
            "type": "string",
            "description": "The conversation text to analyze for topics",
        }
    },
    required=["text"],
)

evaluate_agent_performance_func = FlowsFunctionSchema(
    name="evaluate_agent_performance",
    handler=evaluate_agent_performance,
    description="Evaluate the agent's performance in handling the conversation. Use this after agent responses to provide feedback and recommendations.",
    properties={
        "response": {
            "type": "string",
            "description": "The agent's response text to evaluate",
        }
    },
    required=["response"],
)
