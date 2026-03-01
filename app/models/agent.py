from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Agent(Base):
    """Customer service agent model"""
    __tablename__ = "agents"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    department = Column(String, default="support")
    status = Column(String, default="active")  # active, inactive, on_break
    
    # Performance metrics
    average_response_time = Column(Float, default=0.0)
    average_quality_score = Column(Float, default=0.0)
    total_conversations = Column(Integer, default=0)
    total_resolved = Column(Integer, default=0)
    customer_satisfaction = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", backref="agent_profile")
    performance_metrics = relationship("AgentPerformanceMetric", back_populates="agent")

class AgentPerformanceMetric(Base):
    """Agent performance tracking over time"""
    __tablename__ = "agent_performance_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id"))
    conversation_id = Column(Integer, ForeignKey("conversations.id"))
    
    # Detailed scores
    overall_score = Column(Float, nullable=False)
    response_time_score = Column(Float, default=0.0)
    professionalism_score = Column(Float, default=0.0)
    helpfulness_score = Column(Float, default=0.0)
    resolution_score = Column(Float, default=0.0)
    
    # Metrics
    response_time_seconds = Column(Integer)
    conversation_duration_seconds = Column(Integer)
    messages_count = Column(Integer, default=0)
    
    # Additional data
    feedback = Column(JSON)
    notes = Column(String)
    
    evaluated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    agent = relationship("Agent", back_populates="performance_metrics")
    conversation = relationship("Conversation")
