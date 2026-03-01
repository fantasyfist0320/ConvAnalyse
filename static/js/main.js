// ConvAnalyze Frontend - Main JavaScript

const API_BASE = window.location.protocol + '//' + window.location.host + '/api';
let currentConversationId = null;
let currentWebSocket = null;
let conversations = [];
let analysisUpdateTimeout = null;
let aiAgentEnabled = true; // DEFAULT ON

// DOM Elements
const conversationsList = document.getElementById('conversationsList');
const messagesContainer = document.getElementById('messagesContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const newConversationBtn = document.getElementById('newConversationBtn');
const modal = document.getElementById('newConversationModal');
const newConversationTitle = document.getElementById('newConversationTitle');
const newConversationChannel = document.getElementById('newConversationChannel');
const createConversationBtn = document.getElementById('createConversationBtn');
const modalClose = document.querySelectorAll('.modal-close, .modal-close-btn');
const senderType = document.getElementById('senderType');
const conversationTitleHeader = document.getElementById('conversationTitle');
const analysisPanel = document.getElementById('analysisPanel');
const loadingSpinner = document.getElementById('loadingSpinner');
const aiAgentToggle = document.getElementById('aiAgentToggle');
const aiAgentStatus = document.getElementById('aiAgentStatus');
const voiceTalkBtn = document.getElementById('voiceTalkBtn');
const voiceEndBtn = document.getElementById('voiceEndBtn');
const voiceControls = document.getElementById('voiceControls');
const voiceIndicator = document.getElementById('voiceIndicator');
const voiceStatusText = document.getElementById('voiceStatusText');
const inputHelpText = document.getElementById('inputHelpText');

// Voice state
let voiceWebSocket = null;
let audioContext = null;
let mediaRecorder = null;
let audioStream = null;
let isVoiceActive = false;
let audioProcessor = null;
let audioSource = null;

// Event Listeners
sendBtn.addEventListener('click', sendMessage);
messageInput.addEventListener('keydown', handleKeyPress);
newConversationBtn.addEventListener('click', openNewConversationModal);
createConversationBtn.addEventListener('click', createNewConversation);
modalClose.forEach(btn => btn.addEventListener('click', closeModal));
voiceTalkBtn.addEventListener('click', toggleVoice);
voiceEndBtn.addEventListener('click', endVoiceCall);

// AI Agent Toggle
aiAgentToggle.addEventListener('change', function() {
    aiAgentEnabled = this.checked;
    aiAgentStatus.textContent = aiAgentEnabled ? 'ON' : 'OFF';
    aiAgentStatus.classList.toggle('active', aiAgentEnabled);
    
    // Notify WebSocket of AI agent status
    if (currentWebSocket && currentWebSocket.readyState === WebSocket.OPEN) {
        currentWebSocket.send(JSON.stringify({
            type: 'ai_agent_status',
            enabled: aiAgentEnabled
        }));
    }
    
    showNotification(
        aiAgentEnabled ? 'AI Agent activated - will auto-respond to customer messages' : 'AI Agent deactivated',
        aiAgentEnabled ? 'success' : 'info'
    );
});

// Auto-resize textarea
messageInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkBackendHealth();
    loadConversations();
});

// Check if backend is running
async function checkBackendHealth() {
    try {
        const response = await fetch(API_BASE.replace('/api', '/'));
        if (!response.ok) {
            console.error('Backend not responding properly');
        }
    } catch (error) {
        console.error('Backend connection error:', error);
        showNotification('Backend server is not running. Please start the backend.', 'error');
    }
}

// Load conversations from API
async function loadConversations() {
    try {
        const response = await fetch(`${API_BASE}/conversations/`);
        if (response.ok) {
            const data = await response.json();
            renderConversationsList(data);
        } else {
            renderConversationsList([]);
        }
    } catch (error) {
        console.error('Error loading conversations:', error);
        renderConversationsList([]);
    }
}

// Render conversations list
function renderConversationsList(convos) {
    conversationsList.innerHTML = '';
    conversations = convos;
    
    if (convos.length === 0) {
        conversationsList.innerHTML = '<li style="padding: 16px; text-align: center; color: var(--text-secondary);">No conversations yet. Create one to get started!</li>';
        return;
    }
    
    convos.forEach(conv => {
        const li = document.createElement('li');
        li.className = `conversation-item ${conv.id === currentConversationId ? 'active' : ''}`;
        li.innerHTML = `
            <div class="conversation-item-title">${escapeHtml(conv.title)}</div>
            <div class="conversation-item-meta">${conv.channel} • ${formatDate(conv.created_at)}</div>
            <button class="delete-btn" onclick="deleteConversation(${conv.id}, event)" title="Delete conversation">🗑️</button>
        `;
        li.addEventListener('click', () => selectConversation(conv.id, conv));
        conversationsList.appendChild(li);
    });
}

// Delete conversation
async function deleteConversation(conversationId, event) {
    event.stopPropagation();
    
    if (!confirm('Are you sure you want to delete this conversation? This cannot be undone.')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/conversations/${conversationId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            showNotification('Conversation deleted successfully', 'success');
            
            // Close WebSocket if this was the active conversation
            if (currentConversationId === conversationId) {
                if (currentWebSocket) {
                    currentWebSocket.close();
                    currentWebSocket = null;
                }
                currentConversationId = null;
                messagesContainer.innerHTML = '<div style="padding: 32px; text-align: center; color: var(--text-secondary);">Select a conversation to start chatting</div>';
                analysisPanel.style.display = 'none';
            }
            
            // Reload conversations list
            loadConversations();
        } else {
            showNotification('Failed to delete conversation', 'error');
        }
    } catch (error) {
        console.error('Delete error:', error);
        showNotification('Error deleting conversation', 'error');
    }
}

// Select conversation
async function selectConversation(id, conv) {
    currentConversationId = id;
    conversationTitleHeader.textContent = conv.title;
    
    // Update active state in sidebar
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
    });
    event.currentTarget?.classList.add('active');
    
    // Clear messages and show loading
    messagesContainer.innerHTML = '<div class="loading-messages">Loading messages...</div>';
    
    // Show analysis panel
    analysisPanel.style.display = 'block';
    
    // Connect WebSocket
    connectWebSocket(id);
    
    // Load messages and analysis
    await loadConversationMessages(id);
    await loadConversationAnalysis(id);
}

// Load conversation messages
async function loadConversationMessages(conversationId) {
    try {
        const response = await fetch(`${API_BASE}/conversations/${conversationId}/messages`);
        if (response.ok) {
            const messages = await response.json();
            messagesContainer.innerHTML = '';
            
            if (messages.length === 0) {
                messagesContainer.innerHTML = `
                    <div class="welcome-message">
                        <h3>Conversation Started</h3>
                        <p>Send a message to begin the conversation analysis.</p>
                    </div>
                `;
            } else {
                messages.forEach(msg => {
                    addMessageToUI(msg.content, msg.sender_type, msg.timestamp);
                });
            }
        }
    } catch (error) {
        console.error('Error loading messages:', error);
        messagesContainer.innerHTML = '<div class="error-message">Failed to load messages</div>';
    }
}

// Load conversation analysis
async function loadConversationAnalysis(conversationId) {
    try {
        const response = await fetch(`${API_BASE}/conversations/${conversationId}/analysis`);
        if (response.ok) {
            const analysis = await response.json();
            updateAnalysisDisplay(analysis);
        } else {
            // Analysis doesn't exist yet
            clearAnalysisDisplay();
        }
    } catch (error) {
        console.log('No analysis available yet');
        clearAnalysisDisplay();
    }
}

// Connect WebSocket
function connectWebSocket(conversationId) {
    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${wsProtocol}//${window.location.host}/api/chat/ws/${conversationId}`;
    
    try {
        if (currentWebSocket) {
            currentWebSocket.close();
        }
        
        currentWebSocket = new WebSocket(wsUrl);
        
        currentWebSocket.onopen = () => {
            console.log('WebSocket connected');
            showNotification('Real-time chat connected', 'success');
        };
        
        currentWebSocket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                handleWebSocketMessage(data);
            } catch (error) {
                console.error('Error parsing WebSocket message:', error);
            }
        };
        
        currentWebSocket.onerror = (error) => {
            console.error('WebSocket error:', error);
            showNotification('Connection error. Retrying...', 'warning');
        };
        
        currentWebSocket.onclose = () => {
            console.log('WebSocket disconnected');
        };
    } catch (error) {
        console.error('Error connecting WebSocket:', error);
        showNotification('Could not establish real-time connection', 'error');
    }
}

// Handle WebSocket messages
function handleWebSocketMessage(data) {
    switch (data.type) {
        case 'message':
            // Message from another user - add to UI
            if (data.data) {
                addMessageToUI(data.data.content, data.data.sender_type, data.data.timestamp);
            }
            break;
        
        case 'analysis':
            // Real-time NLP analysis
            if (data.data) {
                updateRealtimeAnalysis(data.data);
            }
            break;
        
        case 'recommendation':
            // Agent recommendation
            if (data.data) {
                showAgentRecommendation(data.data);
            }
            break;
        
        case 'system':
            // System messages
            console.log('System:', data.message);
            break;
        
        case 'error':
            showNotification(data.message, 'error');
            break;
    }
}

// Update real-time analysis
function updateRealtimeAnalysis(analysis) {
    if (analysis.sentiment) {
        const sentimentBadge = document.getElementById('sentimentScore');
        const sentiment = analysis.sentiment;
        sentimentBadge.textContent = `${sentiment.label.toUpperCase()} (${(sentiment.score * 100).toFixed(0)}%)`;
        sentimentBadge.className = `sentiment-badge ${sentiment.label.toLowerCase()}`;
        
        // Show emotion if available
        if (sentiment.emotion && sentiment.emotion !== 'neutral') {
            sentimentBadge.textContent += ` • ${sentiment.emotion}`;
        }
    }
    
    if (analysis.intent) {
        const intentElem = document.getElementById('intentScore');
        const intent = analysis.intent;
        intentElem.textContent = `${intent.primary.replace('_', ' ')} (${(intent.confidence * 100).toFixed(0)}%)`;
    }
    
    // Debounce full analysis update
    if (analysisUpdateTimeout) {
        clearTimeout(analysisUpdateTimeout);
    }
    analysisUpdateTimeout = setTimeout(() => {
        runFullAnalysis();
    }, 2000);
}

// Run full conversation analysis
async function runFullAnalysis() {
    if (!currentConversationId) return;
    
    try {
        const response = await fetch(
            `${API_BASE}/conversations/${currentConversationId}/analyze`,
            { method: 'POST' }
        );
        
        if (response.ok) {
            const analysis = await response.json();
            updateAnalysisDisplay(analysis);
        }
    } catch (error) {
        console.error('Error running analysis:', error);
    }
}

// Update analysis display
function updateAnalysisDisplay(analysis) {
    // Sentiment
    const sentimentBadge = document.getElementById('sentimentScore');
    sentimentBadge.textContent = `${analysis.sentiment_label.toUpperCase()} (${(analysis.sentiment_score * 100).toFixed(0)}%)`;
    sentimentBadge.className = `sentiment-badge ${analysis.sentiment_label.toLowerCase()}`;
    
    // Intent
    document.getElementById('intentScore').textContent = analysis.intent.replace('_', ' ');
    
    // Quality Score
    document.getElementById('qualityScore').textContent = `${(analysis.quality_score * 100).toFixed(0)}%`;
    
    // Topics
    const topicsContainer = document.getElementById('topicsTags');
    topicsContainer.innerHTML = '';
    if (analysis.topics && analysis.topics.length > 0) {
        analysis.topics.forEach(topic => {
            const tag = document.createElement('span');
            tag.className = 'topic-tag';
            tag.textContent = topic.replace('_', ' ');
            topicsContainer.appendChild(tag);
        });
    } else {
        topicsContainer.innerHTML = '<span class="topic-tag">No topics yet</span>';
    }
}

// Clear analysis display
function clearAnalysisDisplay() {
    document.getElementById('sentimentScore').textContent = '—';
    document.getElementById('sentimentScore').className = 'sentiment-badge neutral';
    document.getElementById('intentScore').textContent = '—';
    document.getElementById('qualityScore').textContent = '—';
    document.getElementById('topicsTags').innerHTML = '<span class="topic-tag">Analyzing...</span>';
}

// Show agent recommendation
function showAgentRecommendation(recommendation) {
    const notificationDiv = document.createElement('div');
    notificationDiv.className = 'recommendation-notification';
    notificationDiv.innerHTML = `
        <div class="recommendation-header">
            <span class="recommendation-icon">💡</span>
            <strong>AI Recommendation</strong>
        </div>
        <div class="recommendation-content">${escapeHtml(recommendation.message)}</div>
        ${recommendation.context ? `<div class="recommendation-context">Sentiment: ${recommendation.context.sentiment} | Intent: ${recommendation.context.intent}</div>` : ''}
    `;
    
    // Add to page
    const existingRecommendation = document.querySelector('.recommendation-notification');
    if (existingRecommendation) {
        existingRecommendation.remove();
    }
    
    document.querySelector('.input-area').insertAdjacentElement('beforebegin', notificationDiv);
    
    // Auto-remove after 10 seconds
    setTimeout(() => {
        notificationDiv.remove();
    }, 10000);
}

// Send message
async function sendMessage() {
    const content = messageInput.value.trim();
    
    if (!content) {
        return;
    }
    
    if (!currentConversationId) {
        showNotification('Please create or select a conversation first', 'warning');
        return;
    }
    
    // Clear input immediately
    messageInput.value = '';
    messageInput.style.height = 'auto';
    
    // Don't add message optimistically - wait for WebSocket broadcast to prevent duplicates
    
    try {
        // Send via WebSocket for real-time processing
        if (currentWebSocket && currentWebSocket.readyState === WebSocket.OPEN) {
            currentWebSocket.send(JSON.stringify({
                content: content,
                sender_type: senderType.value,
                metadata: {}
            }));
        } else {
            // Fallback to REST API
            const response = await fetch(
                `${API_BASE}/conversations/${currentConversationId}/messages`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        content: content,
                        sender_type: senderType.value,
                        metadata: {}
                    })
                }
            );
            
            if (!response.ok) {
                throw new Error('Failed to send message');
            }
        }
        
    } catch (error) {
        console.error('Error sending message:', error);
        showNotification('Error sending message', 'error');
    }
}

// Add message to UI
function addMessageToUI(content, sender, timestamp) {
    const messageDiv = document.createElement('div');
    const isSent = sender === 'user' || sender === 'agent';
    const alignmentClass = sender === 'user' ? 'sent' : 'received';
    messageDiv.className = `message ${alignmentClass}`;
    
    const avatar = getSenderAvatar(sender);
    const senderLabel = getSenderLabel(sender);
    const time = formatTime(timestamp);
    
    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <div class="message-sender">${senderLabel}</div>
            <div class="message-text">${escapeHtml(content)}</div>
            <div class="message-time">${time}</div>
        </div>
    `;
    
    // Remove welcome message if exists
    const welcomeMsg = messagesContainer.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
    
    messagesContainer.insertBefore(messageDiv, messagesContainer.firstChild);
}

// Get sender avatar
function getSenderAvatar(sender) {
    switch (sender) {
        case 'user':
            return '👤';
        case 'agent':
            return '👨‍💼';
        case 'system':
            return '⚙️';
        default:
            return '💬';
    }
}

// Get sender label
function getSenderLabel(sender) {
    switch (sender) {
        case 'user':
            return 'Customer';
        case 'agent':
            return 'Support Agent';
        case 'system':
            return 'System';
        default:
            return 'Unknown';
    }
}

// Create new conversation
async function createNewConversation() {
    const title = newConversationTitle.value.trim();
    const channel = newConversationChannel.value;
    
    if (!title) {
        showNotification('Please enter a conversation title', 'warning');
        return;
    }
    
    showLoadingSpinner(true);
    
    try {
        const response = await fetch(`${API_BASE}/conversations/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                title: title,
                channel: channel,
                user_id: 1  // Default user for demo
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to create conversation');
        }
        
        const data = await response.json();
        
        // Reload conversations list
        await loadConversations();
        
        // Select the new conversation
        selectConversation(data.id, data);
        
        // Close modal
        closeModal();
        
        // Reset form
        newConversationTitle.value = '';
        newConversationChannel.value = 'chat';
        
        showNotification('Conversation created successfully', 'success');
    } catch (error) {
        console.error('Error creating conversation:', error);
        showNotification('Error creating conversation', 'error');
    } finally {
        showLoadingSpinner(false);
    }
}

// Open new conversation modal
function openNewConversationModal() {
    modal.style.display = 'flex';
    newConversationTitle.focus();
}

// Close modal
function closeModal() {
    modal.style.display = 'none';
}

// Handle key press
function handleKeyPress(event) {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
        sendMessage();
        event.preventDefault();
    }
}

// Show loading spinner
function showLoadingSpinner(show) {
    loadingSpinner.style.display = show ? 'flex' : 'none';
}

// Show notification
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 16px 20px;
        background-color: ${
            type === 'success' ? '#10b981' :
            type === 'error' ? '#ef4444' :
            type === 'warning' ? '#f59e0b' :
            '#3b82f6'
        };
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        z-index: 1001;
        animation: slideInUp 0.3s ease-out;
        max-width: 400px;
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOutDown 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Utility functions
function formatDate(date) {
    if (!date) return '';
    const d = new Date(date);
    const now = new Date();
    const diffTime = Math.abs(now - d);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays} days ago`;
    
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function formatTime(timestamp) {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    @keyframes slideOutDown {
        from {
            opacity: 1;
            transform: translateY(0);
        }
        to {
            opacity: 0;
            transform: translateY(20px);
        }
    }
    
    .recommendation-notification {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 16px;
        margin: 16px 24px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        animation: slideInUp 0.3s ease-out;
    }
    
    .recommendation-header {
        display: flex;
        align-items: center;
        gap: 8px;
        font-weight: 600;
        margin-bottom: 8px;
    }
    
    .recommendation-icon {
        font-size: 20px;
    }
    
    .recommendation-content {
        font-size: 14px;
        line-height: 1.5;
        margin-bottom: 8px;
    }
    
    .recommendation-context {
        font-size: 12px;
        opacity: 0.9;
        font-style: italic;
    }
`;
document.head.appendChild(style);

// Close modal when clicking outside
window.addEventListener('click', (event) => {
    if (event.target === modal) {
        closeModal();
    }
});

// Keyboard shortcut for new conversation
document.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'n') {
        event.preventDefault();
        openNewConversationModal();
    }
});

// ==================== Voice Functions ====================

async function toggleVoice() {
    if (isVoiceActive) {
        endVoiceCall();
    } else {
        startVoiceCall();
    }
}

async function startVoiceCall() {
    try {
        // Get microphone access
        audioStream = await navigator.mediaDevices.getUserMedia({
            audio: { 
                echoCancellation: true, 
                noiseSuppression: true, 
                autoGainControl: true 
            }
        });

        // Create audio context
        audioContext = new (window.AudioContext || window.webkitAudioContext)({ 
            sampleRate: 16000 
        });

        // Connect to voice WebSocket
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/api/voice/ws`;
        
        voiceWebSocket = new WebSocket(wsUrl);
        voiceWebSocket.binaryType = 'arraybuffer';

        voiceWebSocket.onopen = () => {
            console.log('Voice WebSocket connected');
            isVoiceActive = true;
            updateVoiceUI('connected');
            startAudioCapture();
            
            // Clear and prepare UI for voice mode
            const welcomeMsg = messagesContainer.querySelector('.welcome-message');
            if (welcomeMsg) welcomeMsg.remove();
            
            addVoiceTranscript('system', '🎙️ Voice call started. The AI agent will greet you shortly...');
            
            // Show analysis panel for live metrics
            if (analysisPanel) {
                analysisPanel.style.display = 'block';
            }
        };

        voiceWebSocket.onmessage = (event) => {
            if (event.data instanceof ArrayBuffer) {
                playAudio(event.data);
            } else {
                try {
                    const data = JSON.parse(event.data);
                    handleVoiceMessage(data);
                } catch (e) {
                    console.log('Received text:', event.data);
                }
            }
        };

        voiceWebSocket.onerror = (error) => {
            console.error('Voice WebSocket error:', error);
            showNotification('Voice connection error', 'error');
            endVoiceCall();
        };

        voiceWebSocket.onclose = () => {
            console.log('Voice WebSocket closed');
            endVoiceCall();
        };

    } catch (error) {
        console.error('Error starting voice call:', error);
        showNotification(`Could not access microphone: ${error.message}`, 'error');
        endVoiceCall();
    }
}

async function startAudioCapture() {
    try {
        // Use AudioWorklet or ScriptProcessorNode to get raw PCM data
        audioSource = audioContext.createMediaStreamSource(audioStream);
        audioProcessor = audioContext.createScriptProcessor(4096, 1, 1);
        
        audioProcessor.onaudioprocess = (e) => {
            if (voiceWebSocket && voiceWebSocket.readyState === WebSocket.OPEN) {
                const inputData = e.inputBuffer.getChannelData(0);
                // Convert float32 to int16 PCM
                const pcmData = new Int16Array(inputData.length);
                for (let i = 0; i < inputData.length; i++) {
                    const s = Math.max(-1, Math.min(1, inputData[i]));
                    pcmData[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                }
                voiceWebSocket.send(pcmData.buffer);
                updateVoiceUI('listening');
            }
        };
        
        audioSource.connect(audioProcessor);
        audioProcessor.connect(audioContext.destination);
        
        console.log('Audio capture started (raw PCM)');
    } catch (error) {
        console.error('Error starting audio capture:', error);
        showNotification('Audio capture failed', 'error');
    }
}

async function playAudio(audioData) {
    try {
        updateVoiceUI('speaking');
        const audioBuffer = await audioContext.decodeAudioData(audioData);
        const source = audioContext.createBufferSource();
        source.buffer = audioBuffer;
        source.connect(audioContext.destination);
        source.onended = () => {
            updateVoiceUI('listening');
        };
        source.start();
    } catch (error) {
        console.error('Error playing audio:', error);
    }
}

function handleVoiceMessage(data) {
    if (data.type === 'transcript') {
        const role = data.role || 'assistant';
        const text = data.text || '';
        addVoiceTranscript(role, text);
    } else if (data.type === 'message') {
        addVoiceTranscript('assistant', data.text || '');
    } else if (data.type === 'analytics') {
        // Process analytics in background without blocking
        setTimeout(() => processVoiceAnalytics(data), 0);
    } else if (data.type === 'sentiment') {
        setTimeout(() => updateVoiceAnalyticsBadge('sentiment', data), 0);
    } else if (data.type === 'intent') {
        setTimeout(() => updateVoiceAnalyticsBadge('intent', data), 0);
    } else if (data.type === 'topics') {
        setTimeout(() => updateVoiceAnalyticsBadge('topics', data), 0);
    }
}

function addVoiceTranscript(role, text) {
    // Remove welcome message if it exists
    const welcomeMsg = messagesContainer.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `voice-message ${role}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    const labelSpan = document.createElement('strong');
    labelSpan.textContent = role === 'user' ? 'You: ' : role === 'assistant' ? 'AI Agent: ' : 'System: ';
    labelSpan.style.marginRight = '0.5rem';
    labelSpan.style.opacity = '0.8';
    
    const textSpan = document.createElement('span');
    textSpan.textContent = text;
    
    contentDiv.appendChild(labelSpan);
    contentDiv.appendChild(textSpan);
    messageDiv.appendChild(contentDiv);
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function processVoiceAnalytics(data) {
    // Process analytics asynchronously
    requestAnimationFrame(() => {
        if (data.sentiment) {
            updateVoiceAnalyticsBadge('sentiment', data.sentiment);
        }
        if (data.intent) {
            updateVoiceAnalyticsBadge('intent', data.intent);
        }
        if (data.topics) {
            updateVoiceAnalyticsBadge('topics', data.topics);
        }
        if (data.performance) {
            updateVoiceAnalyticsBadge('performance', data.performance);
        }
    });
}

function updateVoiceAnalyticsBadge(type, data) {
    // Create or update analytics badge in analysis panel
    if (!analysisPanel || analysisPanel.style.display === 'none') {
        analysisPanel.style.display = 'block';
    }
    
    requestAnimationFrame(() => {
        if (type === 'sentiment' && data.sentiment) {
            const sentimentEl = document.getElementById('sentimentScore');
            if (sentimentEl) {
                sentimentEl.textContent = data.sentiment;
                sentimentEl.className = `sentiment-badge sentiment-${data.sentiment.toLowerCase()}`;
            }
        } else if (type === 'intent' && data.intent) {
            const intentEl = document.getElementById('intentScore');
            if (intentEl) {
                intentEl.textContent = data.intent;
            }
        } else if (type === 'topics' && data.topics) {
            const topicsEl = document.getElementById('topicsTags');
            if (topicsEl) {
                topicsEl.innerHTML = '';
                (Array.isArray(data.topics) ? data.topics : [data.topics]).forEach(topic => {
                    const tag = document.createElement('span');
                    tag.className = 'tag voice-analytics-badge';
                    tag.textContent = topic;
                    topicsEl.appendChild(tag);
                });
            }
        }
    });
}

function endVoiceCall() {
    isVoiceActive = false;
    
    if (audioProcessor) {
        audioProcessor.disconnect();
        audioProcessor = null;
    }
    
    if (audioSource) {
        audioSource.disconnect();
        audioSource = null;
    }
    
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
    }
    
    if (audioStream) {
        audioStream.getTracks().forEach(track => track.stop());
        audioStream = null;
    }
    
    if (audioContext) {
        audioContext.close();
        audioContext = null;
    }
    
    if (voiceWebSocket) {
        voiceWebSocket.close();
        voiceWebSocket = null;
    }
    
    mediaRecorder = null;
    
    updateVoiceUI('disconnected');
    addVoiceTranscript('system', '📞 Voice call ended. Thank you!');
}

function updateVoiceUI(state) {
    if (state === 'connected') {
        voiceTalkBtn.classList.add('active');
        voiceControls.style.display = 'flex';
        messageInput.style.display = 'none';
        sendBtn.style.display = 'none';
        senderType.parentElement.style.display = 'none';
        inputHelpText.style.display = 'none';
        voiceStatusText.textContent = '✅ Connected';
        voiceIndicator.className = 'voice-indicator';
    } else if (state === 'listening') {
        voiceStatusText.textContent = '🎤 Listening...';
        voiceIndicator.className = 'voice-indicator listening';
    } else if (state === 'speaking') {
        voiceStatusText.textContent = '🔊 AI Speaking...';
        voiceIndicator.className = 'voice-indicator speaking';
    } else if (state === 'disconnected') {
        voiceTalkBtn.classList.remove('active');
        voiceControls.style.display = 'none';
        messageInput.style.display = 'block';
        sendBtn.style.display = 'flex';
        senderType.parentElement.style.display = 'block';
        inputHelpText.style.display = 'block';
    }
}


