"""
Analytics models for tracking conversation metrics over time
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class ConversationMetrics(Base):
    """Track conversation metrics over time for analysis"""
    __tablename__ = "conversation_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Sentiment tracking
    sentiment_score = Column(Float)  # -1 to 1
    sentiment_label = Column(String(50))  # positive, negative, neutral
    emotion = Column(String(50))  # joy, anger, sadness, fear, etc.
    emotion_score = Column(Float)  # 0 to 1
    
    # Satisfaction tracking
    satisfaction_score = Column(Float)  # 0 to 100
    frustration_level = Column(Float)  # 0 to 100
    
    # Intent and topic
    intent = Column(String(100))
    confidence = Column(Float)
    topics = Column(JSON)  # List of topics detected
    
    # Agent actions
    agent_action_taken = Column(String(255), nullable=True)
    escalated_to_human = Column(Integer, default=0)  # Boolean as int
    
    # Conversation quality
    response_time_ms = Column(Integer, nullable=True)
    
    conversation = relationship("Conversation", back_populates="metrics")
    
class TopicEvolution(Base):
    """Track how topics evolve throughout a conversation"""
    __tablename__ = "topic_evolution"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    message_sequence = Column(Integer)  # Order in conversation
    
    topic_name = Column(String(100))
    topic_weight = Column(Float)  # Relevance score 0-1
    keywords = Column(JSON)  # Top keywords for this topic
    
    conversation = relationship("Conversation")

class SatisfactionSnapshot(Base):
    """Periodic satisfaction snapshots for dashboard"""
    __tablename__ = "satisfaction_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    snapshot_time = Column(DateTime, default=datetime.utcnow, index=True)
    
    overall_satisfaction = Column(Float)  # 0-100
    sentiment_trend = Column(String(50))  # improving, declining, stable
    emotion_distribution = Column(JSON)  # {joy: 0.3, sadness: 0.1, ...}
    frustration_indicator = Column(Float)  # 0-100
    
    # Predictive
    churn_risk_score = Column(Float)  # 0-100
    escalation_likelihood = Column(Float)  # 0-100
    
    conversation = relationship("Conversation")
