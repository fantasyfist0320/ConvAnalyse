"""
Analytics Service for tracking conversation metrics and generating insights
"""
from typing import Dict, List, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.models.analytics import ConversationMetrics, TopicEvolution, SatisfactionSnapshot
from app.models.conversation import Conversation, Message
import logging

logger = logging.getLogger("analytics_service")

class AnalyticsService:
    """Service for tracking and analyzing conversation metrics"""
    
    def track_message_metrics(
        self,
        db: Session,
        conversation_id: int,
        message_id: int,
        sentiment: Dict[str, Any],
        intent: Dict[str, Any],
        agent_action: str = None,
        escalated: bool = False
    ):
        """Track metrics for a single message"""
        try:
            metric = ConversationMetrics(
                conversation_id=conversation_id,
                message_id=message_id,
                timestamp=datetime.utcnow(),
                sentiment_score=sentiment.get('score', 0.5),
                sentiment_label=sentiment.get('label', 'neutral'),
                emotion=sentiment.get('emotion', 'neutral'),
                emotion_score=sentiment.get('emotions', {}).get(sentiment.get('emotion', 'neutral'), 0),
                satisfaction_score=self._calculate_satisfaction(sentiment),
                frustration_level=self._calculate_frustration(sentiment),
                intent=intent.get('primary_intent', 'general'),
                confidence=intent.get('confidence', 0.5),
                topics=intent.get('topics', []),
                agent_action_taken=agent_action,
                escalated_to_human=1 if escalated else 0
            )
            
            db.add(metric)
            db.commit()
            
            # Update satisfaction snapshot every 3 messages
            message_count = db.query(ConversationMetrics).filter(
                ConversationMetrics.conversation_id == conversation_id
            ).count()
            
            if message_count % 3 == 0:
                self._create_satisfaction_snapshot(db, conversation_id)
            
        except Exception as e:
            logger.error(f"Error tracking message metrics: {e}")
            db.rollback()
    
    def track_topic_evolution(
        self,
        db: Session,
        conversation_id: int,
        message_sequence: int,
        topics: List[Dict[str, Any]]
    ):
        """Track how topics evolve over the conversation"""
        try:
            for topic in topics:
                topic_entry = TopicEvolution(
                    conversation_id=conversation_id,
                    timestamp=datetime.utcnow(),
                    message_sequence=message_sequence,
                    topic_name=topic.get('name', 'unknown'),
                    topic_weight=topic.get('weight', 0),
                    keywords=topic.get('keywords', [])
                )
                db.add(topic_entry)
            
            db.commit()
        except Exception as e:
            logger.error(f"Error tracking topic evolution: {e}")
            db.rollback()
    
    def _calculate_satisfaction(self, sentiment: Dict[str, Any]) -> float:
        """Calculate satisfaction score (0-100) from sentiment"""
        score = sentiment.get('score', 0.5)
        # Convert -1 to 1 scale to 0 to 100
        return ((score + 1) / 2) * 100
    
    def _calculate_frustration(self, sentiment: Dict[str, Any]) -> float:
        """Calculate frustration level (0-100) from emotions"""
        emotions = sentiment.get('emotions', {})
        frustration_emotions = ['anger', 'disgust', 'fear', 'sadness']
        
        frustration_score = sum(emotions.get(emotion, 0) for emotion in frustration_emotions)
        return min(frustration_score * 100, 100)
    
    def _create_satisfaction_snapshot(self, db: Session, conversation_id: int):
        """Create a satisfaction snapshot for dashboard"""
        try:
            # Get recent metrics (last 5 messages)
            recent_metrics = db.query(ConversationMetrics).filter(
                ConversationMetrics.conversation_id == conversation_id
            ).order_by(desc(ConversationMetrics.timestamp)).limit(5).all()
            
            if not recent_metrics:
                return
            
            # Calculate averages
            avg_satisfaction = sum(m.satisfaction_score for m in recent_metrics) / len(recent_metrics)
            avg_frustration = sum(m.frustration_level for m in recent_metrics) / len(recent_metrics)
            
            # Determine trend
            if len(recent_metrics) >= 3:
                older_avg = sum(m.satisfaction_score for m in recent_metrics[-3:]) / 3
                newer_avg = sum(m.satisfaction_score for m in recent_metrics[:2]) / 2
                
                if newer_avg > older_avg + 10:
                    trend = "improving"
                elif newer_avg < older_avg - 10:
                    trend = "declining"
                else:
                    trend = "stable"
            else:
                trend = "stable"
            
            # Calculate emotion distribution
            emotion_counts = {}
            for m in recent_metrics:
                emotion = m.emotion
                emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            
            total = len(recent_metrics)
            emotion_distribution = {k: v/total for k, v in emotion_counts.items()}
            
            # Calculate churn risk
            churn_risk = self._calculate_churn_risk(avg_satisfaction, avg_frustration, trend)
            
            # Calculate escalation likelihood
            escalation_count = sum(1 for m in recent_metrics if m.escalated_to_human)
            escalation_likelihood = (escalation_count / len(recent_metrics)) * 100
            
            snapshot = SatisfactionSnapshot(
                conversation_id=conversation_id,
                snapshot_time=datetime.utcnow(),
                overall_satisfaction=avg_satisfaction,
                sentiment_trend=trend,
                emotion_distribution=emotion_distribution,
                frustration_indicator=avg_frustration,
                churn_risk_score=churn_risk,
                escalation_likelihood=escalation_likelihood
            )
            
            db.add(snapshot)
            db.commit()
            
        except Exception as e:
            logger.error(f"Error creating satisfaction snapshot: {e}")
            db.rollback()
    
    def _calculate_churn_risk(self, satisfaction: float, frustration: float, trend: str) -> float:
        """Calculate churn risk score (0-100)"""
        base_risk = (100 - satisfaction)  # Low satisfaction = high risk
        frustration_factor = frustration * 0.5  # Frustration adds to risk
        
        trend_multiplier = {
            "improving": 0.7,
            "stable": 1.0,
            "declining": 1.5
        }
        
        risk = (base_risk + frustration_factor) * trend_multiplier.get(trend, 1.0)
        return min(risk, 100)
    
    def get_conversation_timeline(self, db: Session, conversation_id: int) -> Dict[str, Any]:
        """Get timeline data for dashboard visualization"""
        metrics = db.query(ConversationMetrics).filter(
            ConversationMetrics.conversation_id == conversation_id
        ).order_by(ConversationMetrics.timestamp).all()
        
        if not metrics:
            return {"error": "No metrics found"}
        
        timeline = {
            "timestamps": [m.timestamp.isoformat() for m in metrics],
            "satisfaction_scores": [m.satisfaction_score for m in metrics],
            "sentiment_scores": [m.sentiment_score for m in metrics],
            "frustration_levels": [m.frustration_level for m in metrics],
            "emotions": [m.emotion for m in metrics],
            "intents": [m.intent for m in metrics],
            "agent_actions": [m.agent_action_taken for m in metrics if m.agent_action_taken],
            "escalations": [i for i, m in enumerate(metrics) if m.escalated_to_human]
        }
        
        return timeline
    
    def get_topic_timeline(self, db: Session, conversation_id: int) -> Dict[str, Any]:
        """Get topic evolution timeline"""
        topics = db.query(TopicEvolution).filter(
            TopicEvolution.conversation_id == conversation_id
        ).order_by(TopicEvolution.message_sequence).all()
        
        if not topics:
            return {"error": "No topics found"}
        
        # Group by topic name
        topic_map = {}
        for topic in topics:
            name = topic.topic_name
            if name not in topic_map:
                topic_map[name] = {
                    "name": name,
                    "timeline": [],
                    "weights": [],
                    "keywords": []
                }
            
            topic_map[name]["timeline"].append(topic.timestamp.isoformat())
            topic_map[name]["weights"].append(topic.topic_weight)
            topic_map[name]["keywords"].append(topic.keywords)
        
        return {
            "topics": list(topic_map.values())
        }
    
    def get_latest_snapshot(self, db: Session, conversation_id: int) -> Dict[str, Any]:
        """Get the latest satisfaction snapshot"""
        snapshot = db.query(SatisfactionSnapshot).filter(
            SatisfactionSnapshot.conversation_id == conversation_id
        ).order_by(desc(SatisfactionSnapshot.snapshot_time)).first()
        
        if not snapshot:
            return {"error": "No snapshot found"}
        
        return {
            "satisfaction": snapshot.overall_satisfaction,
            "trend": snapshot.sentiment_trend,
            "emotions": snapshot.emotion_distribution,
            "frustration": snapshot.frustration_indicator,
            "churn_risk": snapshot.churn_risk_score,
            "escalation_likelihood": snapshot.escalation_likelihood,
            "timestamp": snapshot.snapshot_time.isoformat()
        }

# Singleton
analytics_service = AnalyticsService()
