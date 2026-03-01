from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
import logging
from datetime import datetime
from pathlib import Path
from app.core.database import get_db
from app.models.conversation import Conversation, Message, ConversationAnalysis
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse, MessageCreate, 
    MessageResponse, AnalysisResponse, ConversationStats,
    ConversationWithAnalysis
)
from app.services.nlp_service import nlp_service
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

# Setup logging
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

logger = logging.getLogger("conversations")
logger.setLevel(logging.INFO)

log_file = logs_dir / f"conversations_{datetime.now().strftime('%Y%m%d')}.log"
file_handler = logging.FileHandler(log_file)
file_handler.setLevel(logging.INFO)

formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

@router.post("/", response_model=ConversationResponse)
async def create_conversation(
    conversation: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """Create a new conversation"""
    # Use authenticated user's ID if available, otherwise use provided user_id
    user_id = current_user.id if current_user else conversation.user_id
    
    db_conversation = Conversation(
        user_id=user_id,
        title=conversation.title or f"Conversation {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        channel=conversation.channel
    )
    db.add(db_conversation)
    db.commit()
    db.refresh(db_conversation)
    
    logger.info(f"Created conversation {db_conversation.id} - Title: {db_conversation.title}, Channel: {db_conversation.channel}")
    
    return db_conversation

@router.get("/", response_model=List[ConversationResponse])
async def list_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    channel: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """List all conversations with optional filtering"""
    query = db.query(Conversation)
    
    # Filter by user if authenticated
    if current_user:
        query = query.filter(Conversation.user_id == current_user.id)
    
    # Apply filters
    if status:
        query = query.filter(Conversation.status == status)
    if channel:
        query = query.filter(Conversation.channel == channel)
    
    # Order by most recent
    query = query.order_by(desc(Conversation.created_at))
    
    conversations = query.offset(skip).limit(limit).all()
    return conversations

@router.get("/stats", response_model=ConversationStats)
async def get_conversation_stats(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get overall conversation statistics"""
    query = db.query(Conversation)
    
    if current_user:
        query = query.filter(Conversation.user_id == current_user.id)
    
    total_conversations = query.count()
    active_conversations = query.filter(Conversation.status == "active").count()
    
    # Get total messages
    messages_query = db.query(Message)
    if current_user:
        messages_query = messages_query.join(Conversation).filter(
            Conversation.user_id == current_user.id
        )
    total_messages = messages_query.count()
    
    # Calculate average sentiment from analyses
    analysis_query = db.query(func.avg(ConversationAnalysis.sentiment_score))
    if current_user:
        analysis_query = analysis_query.join(Conversation).filter(
            Conversation.user_id == current_user.id
        )
    avg_sentiment = analysis_query.scalar() or 0.5
    
    # Get top intents
    intent_query = db.query(
        ConversationAnalysis.intent,
        func.count(ConversationAnalysis.id).label("count")
    ).group_by(ConversationAnalysis.intent).order_by(desc("count")).limit(5)
    
    if current_user:
        intent_query = intent_query.join(Conversation).filter(
            Conversation.user_id == current_user.id
        )
    
    top_intents = [
        {"intent": row[0], "count": row[1]} 
        for row in intent_query.all()
    ]
    
    return {
        "total_conversations": total_conversations,
        "active_conversations": active_conversations,
        "total_messages": total_messages,
        "average_sentiment": float(avg_sentiment),
        "top_intents": top_intents,
        "top_topics": ["customer_service", "support", "billing"]  # Simplified for now
    }

@router.get("/{conversation_id}", response_model=ConversationWithAnalysis)
async def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Get conversation by ID with all messages and analysis"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return conversation

@router.patch("/{conversation_id}/status")
async def update_conversation_status(
    conversation_id: int,
    status: str,
    db: Session = Depends(get_db)
):
    """Update conversation status (active, closed, archived)"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if status not in ["active", "closed", "archived"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    conversation.status = status
    db.commit()
    
    return {"message": f"Conversation status updated to {status}"}

@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def add_message(
    conversation_id: int,
    message: MessageCreate,
    db: Session = Depends(get_db)
):
    """Add a message to conversation"""
    # Check if conversation exists
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        logger.error(f"Attempt to add message to non-existent conversation {conversation_id}")
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    db_message = Message(
        conversation_id=conversation_id,
        content=message.content,
        sender_type=message.sender_type,
        message_metadata=message.message_metadata
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    
    logger.info(f"Message added - Conversation: {conversation_id}, Sender: {message.sender_type}, Content: {message.content[:50]}...")
    
    return db_message

@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_messages(
    conversation_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Get all messages in a conversation"""
    # Check if conversation exists
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.timestamp).offset(skip).limit(limit).all()
    
    return messages

@router.post("/{conversation_id}/analyze", response_model=AnalysisResponse)
async def analyze_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Perform comprehensive NLP analysis on conversation"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Get all messages
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.timestamp).all()
    
    if not messages:
        raise HTTPException(
            status_code=400,
            detail="No messages to analyze in this conversation"
        )
    
    message_texts = [msg.content for msg in messages]
    last_message = messages[-1].content
    
    # Perform NLP analysis
    sentiment = await nlp_service.analyze_sentiment(last_message)
    intent_result = await nlp_service.detect_intent(last_message)
    topics = await nlp_service.extract_topics(message_texts)
    summary = await nlp_service.summarize_conversation(message_texts)
    
    # Calculate quality score based on sentiment and confidence
    quality_score = (
        sentiment["score"] * 0.6 + 
        sentiment.get("confidence", 0.8) * 0.2 +
        intent_result.get("confidence", 0.8) * 0.2
    )
    
    # Extract primary intent
    primary_intent = intent_result.get("primary_intent", "general")
    
    # Save or update analysis
    analysis = db.query(ConversationAnalysis).filter(
        ConversationAnalysis.conversation_id == conversation_id
    ).first()
    
    if analysis:
        analysis.sentiment_score = sentiment["score"]
        analysis.sentiment_label = sentiment["label"]
        analysis.intent = primary_intent
        analysis.topics = topics
        analysis.summary = summary
        analysis.quality_score = quality_score
    else:
        analysis = ConversationAnalysis(
            conversation_id=conversation_id,
            sentiment_score=sentiment["score"],
            sentiment_label=sentiment["label"],
            intent=primary_intent,
            topics=topics,
            summary=summary,
            quality_score=quality_score
        )
        db.add(analysis)
    
    db.commit()
    db.refresh(analysis)
    
    return analysis

@router.get("/{conversation_id}/analysis", response_model=AnalysisResponse)
async def get_analysis(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Get existing conversation analysis"""
    analysis = db.query(ConversationAnalysis).filter(
        ConversationAnalysis.conversation_id == conversation_id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found. Run analysis first using POST /{conversation_id}/analyze"
        )
    
    return analysis

@router.get("/{conversation_id}/recommendation")
async def get_agent_recommendation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Get AI-powered recommendation for agent"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Get recent messages
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(desc(Message.timestamp)).limit(5).all()
    
    if not messages:
        return {"recommendation": "Start by greeting the customer warmly and asking how you can help."}
    
    # Get recent analysis or perform quick analysis
    last_message = messages[0].content
    sentiment = await nlp_service.analyze_sentiment(last_message)
    intent_result = await nlp_service.detect_intent(last_message)
    
    # Build context
    context = "\n".join([msg.content for msg in reversed(messages)])
    
    recommendation = await nlp_service.generate_agent_recommendation(
        conversation_context=context,
        customer_intent=intent_result.get("primary_intent", "general"),
        sentiment=sentiment.get("label", "neutral")
    )
    
    return {
        "recommendation": recommendation,
        "sentiment": sentiment.get("label"),
        "intent": intent_result.get("primary_intent"),
        "confidence": intent_result.get("confidence", 0.5)
    }

@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Delete a conversation and all its messages"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Delete all messages
    db.query(Message).filter(Message.conversation_id == conversation_id).delete()
    
    # Delete analysis
    db.query(ConversationAnalysis).filter(
        ConversationAnalysis.conversation_id == conversation_id
    ).delete()
    
    # Delete conversation
    db.delete(conversation)
    db.commit()
    
    return {"message": "Conversation deleted successfully"}
