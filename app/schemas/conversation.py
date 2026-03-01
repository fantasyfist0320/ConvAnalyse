from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any

class MessageBase(BaseModel):
    content: str
    sender_type: str
    message_metadata: Optional[Dict[str, Any]] = None

class MessageCreate(BaseModel):
    content: str
    sender_type: str = "user"
    message_metadata: Optional[Dict[str, Any]] = None

class MessageResponse(MessageBase):
    id: int
    conversation_id: int
    timestamp: datetime
    
    class Config:
        from_attributes = True

class ConversationBase(BaseModel):
    title: Optional[str] = None
    channel: str = "chat"

class ConversationCreate(BaseModel):
    user_id: int = 1  # Default user for demo
    title: Optional[str] = "New Conversation"
    channel: str = "chat"

class ConversationResponse(ConversationBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    messages: List[MessageResponse] = []
    
    class Config:
        from_attributes = True

class ConversationWithAnalysis(ConversationResponse):
    analysis: Optional["AnalysisResponse"] = None

class AnalysisResponse(BaseModel):
    id: int
    conversation_id: int
    sentiment_score: float
    sentiment_label: str
    intent: str
    topics: List[str]
    summary: str
    quality_score: float
    analyzed_at: datetime
    
    class Config:
        from_attributes = True

class RealtimeAnalysis(BaseModel):
    """Real-time analysis for WebSocket responses"""
    sentiment: Dict[str, Any]
    intent: Dict[str, Any]
    recommendation: Optional[str] = None

class ConversationStats(BaseModel):
    """Statistics for conversations"""
    total_conversations: int
    active_conversations: int
    total_messages: int
    average_sentiment: float
    top_intents: List[Dict[str, Any]]
    top_topics: List[str]
