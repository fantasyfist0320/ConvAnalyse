# ConvAnalyse

A simplified, modern Customer Conversational Intelligence Platform with **AUTONOMOUS AI AGENT** that makes real-time decisions to reduce customer churn. Built with FastAPI, SQLite, and LangChain.

## ✨ Key Features

### 🤖 Autonomous AI Agent (Default ON)
- **Makes Real Decisions** - Applies discounts, issues refunds, upgrades shipping autonomously
- **Proactive Actions** - Detects frustration and acts immediately without asking
- **8 Agent Tools** - Discount codes, refunds, shipping upgrades, compensation, tickets, returns, callbacks, escalation
- **Churn Prevention** - Smart decisions based on sentiment and order status
- **Action Logging** - All agent actions logged with timestamps

### 💬 Real-Time Chat & Analysis
- **WebSocket Support** - Real-time bidirectional communication
- **Live Sentiment Analysis** - Instant emotion detection
- **Intent Recognition** - Understand customer needs
- **Pattern Detection** - Auto-detect order IDs, tracking numbers, SKUs
- **Context-Aware** - Agent remembers conversation history

### 📊 Developer Tools
- **Developer Dashboard** (`/dev`) - System monitoring, agent testing, API explorer
- **Real-time Logs** - WebSocket and conversation activity
- **Data Explorer** - View orders, products, tracking data
- **Agent Tool Testing** - Test autonomous actions in sandbox

### 🎙️ Voice Mode with Real-Time Intelligence
- **Integrated Voice Pipeline** - Click "Talk to Agent" button for seamless voice interaction
- **Live Transcription** - Real-time speech-to-text with visual feedback
- **Natural Conversations** - Powered by Pipecat Flows for intelligent dialogue management
- **Background Analytics** - Non-blocking sentiment, intent, and topic analysis during calls
- **Beautiful Animations** - Smooth transitions, pulsing indicators, and message animations
- **Multi-Provider Support** - OpenAI, Anthropic, Google, AWS Bedrock LLM options
- **Professional TTS** - High-quality voice synthesis with OpenAI or Cartesia
- **Deepgram STT** - Industry-leading speech recognition

**Voice Features:**
- 🎤 One-click voice activation from main chat UI
- 📝 Live transcription display as conversation messages
- 🎨 Stunning visual feedback (listening/speaking states)
- 📊 Real-time analytics without conversation lag
- 🔄 Seamless switching between text and voice modes
- 🎯 Context-aware AI responses in natural voice

## Quick Start

### 1. Install Dependencies

```bash
# Using uv (recommended)
uv sync

# The project uses uv for dependency management
```

### 2. Configure Environment

```bash
cp .env.example .env
# Add your OpenAI API key to .env
# OPENAI_API_KEY=sk-...

# Voice Mode Configuration (Optional)
# VOICE_ENABLED=true
# DEEPGRAM_API_KEY=your_deepgram_key  # For speech-to-text
# VOICE_LLM_PROVIDER=openai            # openai|anthropic|google
# VOICE_LLM_MODEL=gpt-4o               # Model for voice conversations
# VOICE_TTS_VOICE_ID=alloy             # OpenAI TTS voice (alloy|echo|fable|onyx|nova|shimmer)
```

### 3. Run the Application

```bash
# Development mode with auto-reload
uv run uvicorn main:app --reload --port 8000
```

### 4. Access the Application

- **Main App**: http://localhost:8000
- **Developer Dashboard**: http://localhost:8000/dev
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

### 5. Use Voice Mode (Optional)

Click the **🎤 Talk to Agent** button in the chat interface to:
- Start a voice conversation with the AI agent
- See live transcriptions appear as messages
- Watch real-time analytics (sentiment, intent, topics)
- Experience smooth animations and visual feedback
- End call anytime with the "📞 End Call" button

## 🤖 AI Agent Capabilities

The autonomous agent can:

1. **Apply Discount Codes**
   - `SORRY25` - 25% off for delays/issues
   - `VIP30` - 30% off for VIP retention
   - `NEXTORDER15` - 15% off next order

2. **Issue Refunds**
   - Full or partial refunds
   - Instant processing
   - Logged with refund ID

3. **Upgrade Shipping**
   - Free upgrade to Express
   - 3-day delivery improvement
   - Auto-updates estimated delivery

4. **Offer Compensation**
   - Store credits
   - Gift cards
   - Value-based compensation

5. **Create Support Tickets**
   - Priority levels (low/medium/high)
   - Category-based routing
   - Auto-description from context

6. **Initiate Returns**
   - Generate RMA numbers
   - Create return labels
   - Track return status

7. **Schedule Callbacks**
   - Customer-preferred time
   - Topic-based scheduling
   - Phone number capture

8. **Escalate to Human**
   - Urgency-based routing
   - Context preservation
   - Seamless handoff

## 🎯 Agent Decision Logic

The AI agent makes autonomous decisions based on:

- **Sentiment Analysis** - Detects frustration, anger, disappointment
- **Order Status** - Processing, shipped, delivered, cancelled
- **Customer Intent** - Refund requests, complaints, inquiries
- **Conversation Context** - Message history and tone
- **Proactive Compensation** - Acts before customer explicitly asks

### Example Scenarios

```
Customer: "My order is late and I'm very frustrated"
Agent Actions:
  ✅ Upgrade shipping to Express (FREE)
  ✅ Apply SORRY25 discount code (25% off)
  ✅ Send empathetic response with specific actions taken

Customer: "This product is defective, very disappointed"
Agent Actions:
  ✅ Issue full refund immediately
  ✅ Initiate return process with RMA
  ✅ Offer $25 store credit as apology
  ✅ Create high-priority support ticket
```

## API Endpoints

### Conversations

- `POST /api/conversations/` - Create a new conversation
- `GET /api/conversations/` - List all conversations
- `GET /api/conversations/{id}` - Get conversation details
- `DELETE /api/conversations/{id}` - Delete conversation
- `GET /api/conversations/{id}/messages` - Get all messages
- `POST /api/conversations/{id}/analyze` - Analyze with AI
- `GET /api/conversations/stats` - Get statistics

### WebSocket

- `WS /api/chat/ws/{conversation_id}` - Real-time chat with AI agent
- `WS /api/voice/ws` - Real-time voice pipeline with Pipecat

### Special Routes

- `GET /` - Main chat interface
- `GET /dev` - Developer dashboard
- `GET /health` - Health check
- `GET /api/info` - API information
