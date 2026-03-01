from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from app.core.config import settings
from app.core.database import Base, engine
from app.api.endpoints import analytics, conversations, voice, websocket

# Import all models to ensure they are registered with SQLAlchemy
from app.models.conversation import Conversation, Message, ConversationAnalysis
from app.models.user import User
from app.models.agent import Agent, AgentPerformanceMetric
from app.models.order import Order, OrderItem, Product
from app.models.analytics import ConversationMetrics, TopicEvolution, SatisfactionSnapshot

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Customer Conversational Intelligence Platform powered by LLMs and NLP",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(
    conversations.router,
    prefix="/api/conversations",
    tags=["conversations"]
)
app.include_router(
    websocket.router,
    prefix="/api/chat",
    tags=["websocket"]
)
app.include_router(
    analytics.router,
    prefix="/api/analytics",
    tags=["analytics"]
)
app.include_router(
    voice.router,
    prefix="/api/voice",
    tags=["voice"]
)

@app.get("/")
async def root():
    """Serve the frontend application"""
    return FileResponse(Path("templates/index.html"))

@app.get("/dev")
async def dev_dashboard():
    """Serve the developer dashboard"""
    return FileResponse(Path("templates/dev.html"))


@app.get("/voice")
async def voice_dashboard():
    """Serve the voice dashboard"""
    return FileResponse(Path("templates/voice.html"))

@app.get("/admin")
async def admin_dashboard():
    """Serve the analytics admin dashboard"""
    return FileResponse(Path("templates/admin.html"))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION
    }

@app.get("/api/info")
async def api_info():
    """Get API information"""
    return {
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "Customer Conversational Intelligence Platform",
        "features": [
            "Multi-channel conversation analysis",
            "Real-time sentiment analysis",
            "Intent recognition",
            "Topic modeling",
            "Agent performance evaluation",
            "LLM-powered recommendations",
            "WebSocket real-time communication"
        ],
        "llm_configured": bool(settings.OPENAI_API_KEY),
        "documentation": {
            "swagger": "/docs",
            "redoc": "/redoc"
        }
    }

@app.get("/api")
async def api_root():
    """API root endpoint"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": settings.APP_VERSION}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
