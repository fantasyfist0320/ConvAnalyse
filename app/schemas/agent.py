from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class AgentBase(BaseModel):
    name: str
    email: str
    department: str = "support"

class AgentCreate(AgentBase):
    user_id: int

class AgentUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    status: Optional[str] = None

class AgentResponse(AgentBase):
    id: int
    user_id: int
    status: str
    average_response_time: float
    average_quality_score: float
    total_conversations: int
    total_resolved: int
    customer_satisfaction: float
    created_at: datetime
    
    class Config:
        from_attributes = True

class AgentPerformanceResponse(BaseModel):
    id: int
    agent_id: int
    conversation_id: int
    overall_score: float
    response_time_score: float
    professionalism_score: float
    helpfulness_score: float
    resolution_score: float
    response_time_seconds: Optional[int] = None
    conversation_duration_seconds: Optional[int] = None
    messages_count: int
    evaluated_at: datetime
    
    class Config:
        from_attributes = True
