"""
Analytics API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.analytics_service import analytics_service

router = APIRouter()

@router.get("/{conversation_id}/timeline")
async def get_conversation_timeline(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Get conversation metrics timeline for dashboard"""
    return analytics_service.get_conversation_timeline(db, conversation_id)

@router.get("/{conversation_id}/topics")
async def get_topic_timeline(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Get topic evolution timeline"""
    return analytics_service.get_topic_timeline(db, conversation_id)

@router.get("/{conversation_id}/snapshot")
async def get_satisfaction_snapshot(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """Get latest satisfaction snapshot"""
    return analytics_service.get_latest_snapshot(db, conversation_id)
