from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from typing import Dict, List
import json
import logging
from datetime import datetime
from pathlib import Path
from app.core.database import get_db, SessionLocal
from app.models.conversation import Message, Conversation
from app.services.nlp_service import nlp_service
from app.services.analytics_service import analytics_service
from app.services.agent_tools import agent_tools

router = APIRouter()

# Setup logging
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Create logger
logger = logging.getLogger("websocket")
logger.setLevel(logging.INFO)

# File handler
log_file = logs_dir / f"websocket_{datetime.now().strftime('%Y%m%d')}.log"
file_handler = logging.FileHandler(log_file)
file_handler.setLevel(logging.INFO)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

class ConnectionManager:
    """Manages WebSocket connections for real-time chat"""
    
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = {}
        self.ai_agent_status: Dict[int, bool] = {}  # Track AI agent status per conversation
    
    async def connect(self, websocket: WebSocket, conversation_id: int):
        """Connect a WebSocket client to a conversation"""
        await websocket.accept()
        if conversation_id not in self.active_connections:
            self.active_connections[conversation_id] = []
            self.ai_agent_status[conversation_id] = True  # AI agent DEFAULT ON
        self.active_connections[conversation_id].append(websocket)
        
        logger.info(f"WebSocket connected to conversation {conversation_id}")
        
        await self.send_personal_message({
            "type": "system",
            "message": "Connected to conversation",
            "conversation_id": conversation_id,
            "timestamp": datetime.now().isoformat()
        }, websocket)
    
    def disconnect(self, websocket: WebSocket, conversation_id: int):
        """Disconnect a WebSocket client"""
        if conversation_id in self.active_connections:
            if websocket in self.active_connections[conversation_id]:
                self.active_connections[conversation_id].remove(websocket)
            if not self.active_connections[conversation_id]:
                del self.active_connections[conversation_id]
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to a specific client"""
        await websocket.send_json(message)
    
    async def broadcast_to_conversation(self, message: dict, conversation_id: int):
        """Broadcast message to all clients in a conversation"""
        if conversation_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[conversation_id]:
                try:
                    await connection.send_json(message)
                except:
                    disconnected.append(connection)
            
            # Clean up disconnected clients
            for connection in disconnected:
                self.disconnect(connection, conversation_id)

manager = ConnectionManager()

@router.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: int):
    """
    WebSocket endpoint for real-time chat with live NLP analysis
    
    Clients can send messages and receive:
    - Message confirmations
    - Real-time sentiment analysis
    - Intent detection
    - Agent recommendations
    """
    await manager.connect(websocket, conversation_id)
    db = SessionLocal()
    
    try:
        # Verify conversation exists
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            await manager.send_personal_message({
                "type": "error",
                "message": "Conversation not found"
            }, websocket)
            await websocket.close()
            return
        
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            # Handle AI agent status updates
            if data.get("type") == "ai_agent_status":
                manager.ai_agent_status[conversation_id] = data.get("enabled", False)
                logger.info(f"AI Agent {'enabled' if data.get('enabled') else 'disabled'} for conversation {conversation_id}")
                continue
            
            message_content = data.get("content", "")
            sender_type = data.get("sender_type", "user")
            
            if not message_content:
                await manager.send_personal_message({
                    "type": "error",
                    "message": "Message content cannot be empty"
                }, websocket)
                continue
            
            logger.info(f"Message received - Conversation: {conversation_id}, Sender: {sender_type}, Content: {message_content[:50]}...")
            
            # Save message to database
            db_message = Message(
                conversation_id=conversation_id,
                content=message_content,
                sender_type=sender_type,
                message_metadata=data.get("metadata", {})
            )
            db.add(db_message)
            db.commit()
            db.refresh(db_message)
            
            # Broadcast message to all clients in conversation
            await manager.broadcast_to_conversation({
                "type": "message",
                "data": {
                    "id": db_message.id,
                    "content": message_content,
                    "sender_type": sender_type,
                    "timestamp": db_message.timestamp.isoformat(),
                    "conversation_id": conversation_id
                }
            }, conversation_id)
            
            # Perform real-time NLP analysis
            try:
                # Sentiment analysis
                sentiment = await nlp_service.analyze_sentiment(message_content)
                
                # Intent detection
                intent_result = await nlp_service.detect_intent(message_content)
                
                # Extract topics from recent conversation history
                recent_messages = db.query(Message).filter(
                    Message.conversation_id == conversation_id
                ).order_by(Message.timestamp.desc()).limit(10).all()
                
                message_texts = [msg.content for msg in reversed(recent_messages)]
                topics = await nlp_service.extract_topics(message_texts)
                
                # Add topics to intent_result for tracking
                intent_result["topics"] = [{"name": topic, "weight": 1.0, "keywords": [topic]} for topic in topics]
                
                # Send analysis results
                await manager.broadcast_to_conversation({
                    "type": "analysis",
                    "data": {
                        "message_id": db_message.id,
                        "sentiment": {
                            "score": sentiment.get("score", 0.5),
                            "label": sentiment.get("label", "neutral"),
                            "confidence": sentiment.get("confidence", 0.0),
                            "emotion": sentiment.get("emotion", "neutral")
                        },
                        "intent": {
                            "primary": intent_result.get("primary_intent", "general"),
                            "confidence": intent_result.get("confidence", 0.5)
                        }
                    }
                }, conversation_id)
                
                # Generate agent recommendation if message is from customer
                if sender_type == "user":
                    # Get recent messages for context
                    recent_messages = db.query(Message).filter(
                        Message.conversation_id == conversation_id
                    ).order_by(Message.timestamp.desc()).limit(5).all()
                    
                    context = "\n".join([
                        msg.content for msg in reversed(recent_messages)
                    ])
                    
                    recommendation = await nlp_service.generate_agent_recommendation(
                        conversation_context=context,
                        customer_intent=intent_result.get("primary_intent", "general"),
                        sentiment=sentiment.get("label", "neutral")
                    )
                    
                    logger.info(f"Generated recommendation for conversation {conversation_id}: {recommendation[:50]}...")
                    
                    # Track analytics for user messages
                    message_count = db.query(Message).filter(
                        Message.conversation_id == conversation_id,
                        Message.sender_type == "user"
                    ).count()
                    
                    # Check if escalation is needed
                    escalation_check = agent_tools.check_escalation_needed(
                        sentiment=sentiment.get("label", "neutral"),
                        message_content=message_content,
                        conversation_history_length=message_count
                    )
                    
                    agent_action = None
                    escalated = False
                    
                    # Handle escalation if needed
                    if escalation_check["should_escalate"]:
                        escalation_result = agent_tools.escalate_to_human(
                            reason=escalation_check["reason"],
                            urgency=escalation_check["urgency"],
                            conversation_id=conversation_id
                        )
                        escalated = True
                        agent_action = f"ESCALATED: {escalation_check['reason']}"
                        logger.info(f"🚨 Escalating conversation {conversation_id}: {escalation_check['reason']}")
                        
                        # Notify about escalation
                        await manager.broadcast_to_conversation({
                            "type": "escalation",
                            "data": {
                                "escalation_id": escalation_result["escalation_id"],
                                "reason": escalation_check["reason"],
                                "urgency": escalation_check["urgency"],
                                "message": escalation_result["message"]
                            }
                        }, conversation_id)
                        
                        # Disable AI agent for this conversation
                        manager.ai_agent_status[conversation_id] = False
                    
                    # Track metrics
                    analytics_service.track_message_metrics(
                        db=db,
                        conversation_id=conversation_id,
                        message_id=db_message.id,
                        sentiment=sentiment,
                        intent=intent_result,
                        agent_action=agent_action,
                        escalated=escalated
                    )
                    
                    # Track topic evolution
                    message_sequence = db.query(Message).filter(
                        Message.conversation_id == conversation_id
                    ).count()
                    
                    if intent_result.get("topics"):
                        analytics_service.track_topic_evolution(
                            db=db,
                            conversation_id=conversation_id,
                            message_sequence=message_sequence,
                            topics=intent_result["topics"]
                        )
                    
                    # Send recommendation to agents only
                    await manager.broadcast_to_conversation({
                        "type": "recommendation",
                        "data": {
                            "message": recommendation,
                            "for_message_id": db_message.id,
                            "context": {
                                "sentiment": sentiment.get("label"),
                                "intent": intent_result.get("primary_intent"),
                                "urgency": "high" if sentiment.get("score", 0.5) < 0.3 else "normal",
                                "escalated": escalated
                            }
                        }
                    }, conversation_id)
                    
                    # AI Agent Auto-Response
                    if manager.ai_agent_status.get(conversation_id, False):
                        logger.info(f"AI Agent activated - generating auto-response for conversation {conversation_id}")
                        
                        # Generate AI response based on recommendation and context
                        ai_response = await nlp_service.generate_response_suggestion(
                            conversation_context=context,
                            customer_message=message_content,
                            sentiment=sentiment.get("label", "neutral"),
                            intent=intent_result.get("primary_intent", "general")
                        )
                        
                        # Save AI agent response to database
                        ai_message = Message(
                            conversation_id=conversation_id,
                            content=ai_response,
                            sender_type="agent",
                            message_metadata={"ai_generated": True, "model": "gpt-3.5-turbo"}
                        )
                        db.add(ai_message)
                        db.commit()
                        db.refresh(ai_message)
                        
                        logger.info(f"AI Agent response saved - Conversation: {conversation_id}, Response: {ai_response[:50]}...")
                        
                        # Broadcast AI response
                        await manager.broadcast_to_conversation({
                            "type": "message",
                            "data": {
                                "id": ai_message.id,
                                "content": ai_response,
                                "sender_type": "agent",
                                "timestamp": ai_message.timestamp.isoformat(),
                                "conversation_id": conversation_id,
                                "ai_generated": True
                            }
                        }, conversation_id)
            
            except Exception as e:
                logger.error(f"Real-time analysis error for conversation {conversation_id}: {str(e)}", exc_info=True)
                await manager.send_personal_message({
                    "type": "error",
                    "message": f"Analysis failed: {str(e)}"
                }, websocket)
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected from conversation {conversation_id}")
        manager.disconnect(websocket, conversation_id)
        await manager.broadcast_to_conversation({
            "type": "system",
            "message": "A user disconnected",
            "timestamp": datetime.now().isoformat()
        }, conversation_id)
    
    except Exception as e:
        logger.error(f"WebSocket error for conversation {conversation_id}: {str(e)}", exc_info=True)
        await manager.send_personal_message({
            "type": "error",
            "message": f"Connection error: {str(e)}"
        }, websocket)
    
    finally:
        db.close()

@router.get("/active-conversations")
async def get_active_conversations():
    """Get list of conversations with active WebSocket connections"""
    return {
        "active_conversations": list(manager.active_connections.keys()),
        "total_connections": sum(
            len(connections) 
            for connections in manager.active_connections.values()
        )
    }
