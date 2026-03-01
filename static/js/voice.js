class VoiceConversationClient {
    constructor() {
        this.ws = null;
        this.audioContext = null;
        this.mediaRecorder = null;
        this.audioStream = null;

        this.connectBtn = document.getElementById("connectBtn");
        this.disconnectBtn = document.getElementById("disconnectBtn");
        this.transcript = document.getElementById("transcript");
        this.connectionStatus = document.getElementById("connectionStatus");
        this.sentimentContent = document.getElementById("sentimentContent");
        this.intentContent = document.getElementById("intentContent");
        this.topicsContent = document.getElementById("topicsContent");
        this.performanceContent = document.getElementById("performanceContent");

        this.analytics = { sentiments: [], intents: [], topics: [], performance: [] };
        this.initEventListeners();
    }

    initEventListeners() {
        this.connectBtn.addEventListener("click", () => this.connect());
        this.disconnectBtn.addEventListener("click", () => this.disconnect());
    }

    async connect() {
        try {
            this.addTranscriptMessage("system", "Connecting to voice service...");

            this.audioStream = await navigator.mediaDevices.getUserMedia({
                audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
            });

            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });

            const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
            const wsUrl = `${protocol}//${window.location.host}/api/voice/ws`;

            this.ws = new WebSocket(wsUrl);
            this.ws.binaryType = "arraybuffer";

            this.ws.onopen = () => this.onWebSocketOpen();
            this.ws.onmessage = (event) => this.onWebSocketMessage(event);
            this.ws.onerror = (error) => this.onWebSocketError(error);
            this.ws.onclose = () => this.onWebSocketClose();
        } catch (error) {
            console.error("Error connecting:", error);
            this.addTranscriptMessage("system", `Connection failed: ${error.message}`);
            this.updateConnectionStatus(false);
        }
    }

    onWebSocketOpen() {
        this.updateConnectionStatus(true);
        this.updateButtons(true);
        this.clearTranscript();
        this.addTranscriptMessage("system", "Connected. Start speaking...");
        this.startAudioCapture();
    }

    async startAudioCapture() {
        try {
            const options = { mimeType: "audio/webm;codecs=opus", audioBitsPerSecond: 16000 };
            this.mediaRecorder = new MediaRecorder(this.audioStream, options);

            this.mediaRecorder.ondataavailable = async (event) => {
                if (event.data.size > 0 && this.ws && this.ws.readyState === WebSocket.OPEN) {
                    const arrayBuffer = await event.data.arrayBuffer();
                    this.ws.send(arrayBuffer);
                }
            };

            this.mediaRecorder.start(100);
        } catch (error) {
            console.error("Error starting audio capture:", error);
            this.addTranscriptMessage("system", `Audio capture failed: ${error.message}`);
        }
    }

    onWebSocketMessage(event) {
        if (event.data instanceof ArrayBuffer) {
            this.playAudio(event.data);
            return;
        }

        try {
            const data = JSON.parse(event.data);
            this.handleStructuredMessage(data);
        } catch (e) {
            console.log("Received text:", event.data);
        }
    }

    handleStructuredMessage(data) {
        if (data.type === "transcript") {
            this.addTranscriptMessage(data.role || "assistant", data.text || "");
            return;
        }
        if (data.type === "sentiment") {
            this.updateSentimentAnalysis(data);
            return;
        }
        if (data.type === "intent") {
            this.updateIntentRecognition(data);
            return;
        }
        if (data.type === "topics") {
            this.updateTopicModeling(data);
            return;
        }
        if (data.type === "performance") {
            this.updateAgentPerformance(data);
            return;
        }
        if (data.type === "analytics") {
            if (data.sentiment) this.updateSentimentAnalysis(data.sentiment);
            if (data.intent) this.updateIntentRecognition(data.intent);
            if (data.topics) this.updateTopicModeling(data.topics);
            if (data.performance) this.updateAgentPerformance(data.performance);
        }
    }

    async playAudio(audioData) {
        try {
            const audioBuffer = await this.audioContext.decodeAudioData(audioData);
            const source = this.audioContext.createBufferSource();
            source.buffer = audioBuffer;
            source.connect(this.audioContext.destination);
            source.start();
        } catch (error) {
            console.error("Error playing audio:", error);
        }
    }

    onWebSocketError(error) {
        console.error("WebSocket error:", error);
        this.addTranscriptMessage("system", "Connection error occurred");
        this.updateConnectionStatus(false);
    }

    onWebSocketClose() {
        this.updateConnectionStatus(false);
        this.updateButtons(false);
        this.addTranscriptMessage("system", "Disconnected");
        this.cleanup();
    }

    disconnect() {
        if (this.ws) {
            this.ws.close();
        }
        this.cleanup();
    }

    cleanup() {
        if (this.mediaRecorder && this.mediaRecorder.state !== "inactive") {
            this.mediaRecorder.stop();
        }
        if (this.audioStream) {
            this.audioStream.getTracks().forEach((track) => track.stop());
            this.audioStream = null;
        }
        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }
        this.mediaRecorder = null;
    }

    updateConnectionStatus(connected) {
        const indicator = this.connectionStatus.querySelector(".status-indicator");
        const text = this.connectionStatus.querySelector(".status-text");
        indicator.classList.toggle("connected", connected);
        indicator.classList.toggle("disconnected", !connected);
        text.textContent = connected ? "Connected" : "Disconnected";
    }

    updateButtons(connected) {
        this.connectBtn.disabled = connected;
        this.disconnectBtn.disabled = !connected;
    }

    clearTranscript() {
        this.transcript.innerHTML = "";
    }

    addTranscriptMessage(role, text) {
        const messageDiv = document.createElement("div");
        messageDiv.className = `transcript-message ${role}`;

        const labelDiv = document.createElement("div");
        labelDiv.className = "message-label";
        labelDiv.textContent = role === "user" ? "You" : role === "assistant" ? "AI Agent" : "System";

        const textDiv = document.createElement("div");
        textDiv.className = "message-text";
        textDiv.textContent = text;

        messageDiv.appendChild(labelDiv);
        messageDiv.appendChild(textDiv);

        const placeholder = this.transcript.querySelector(".transcript-placeholder");
        if (placeholder) placeholder.remove();

        this.transcript.appendChild(messageDiv);
        this.transcript.scrollTop = this.transcript.scrollHeight;
    }

    updateSentimentAnalysis(data) {
        this.analytics.sentiments.push(data);
        const html = `
            <div class="metric">
                <div class="metric-label">Current Sentiment</div>
                <div class="metric-value ${data.sentiment || "neutral"}">
                    ${this.formatSentiment(data.sentiment || "neutral")}
                </div>
            </div>
            <div class="metric">
                <div class="metric-label">Confidence</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${(data.confidence || 0.5) * 100}%"></div>
                </div>
                <div style="margin-top: 5px; font-size: 0.9rem;">
                    ${((data.confidence || 0.5) * 100).toFixed(1)}%
                </div>
            </div>
            ${data.emotions && data.emotions.length > 0 ? `
                <div class="metric">
                    <div class="metric-label">Detected Emotions</div>
                    <div class="tag-list">
                        ${data.emotions.map((emotion) => `<span class="tag">${emotion}</span>`).join("")}
                    </div>
                </div>
            ` : ""}
        `;
        this.sentimentContent.innerHTML = html;
    }

    updateIntentRecognition(data) {
        this.analytics.intents.push(data);
        const html = `
            <div class="metric">
                <div class="metric-label">Detected Intent</div>
                <div class="metric-value">${this.formatIntent(data.intent || "unknown")}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Category</div>
                <div class="tag">${this.formatCategory(data.category || "general")}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Confidence</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${(data.confidence || 0.5) * 100}%"></div>
                </div>
                <div style="margin-top: 5px; font-size: 0.9rem;">
                    ${((data.confidence || 0.5) * 100).toFixed(1)}%
                </div>
            </div>
        `;
        this.intentContent.innerHTML = html;
    }

    updateTopicModeling(data) {
        this.analytics.topics.push(data);
        const topics = data.topics || [];
        const themes = data.recurring_themes || [];
        const html = `
            ${topics.length > 0 ? `
                <div class="metric">
                    <div class="metric-label">Current Topics</div>
                    <div class="tag-list">
                        ${topics.map((topic) => `<span class="tag">${topic}</span>`).join("")}
                    </div>
                </div>
            ` : ""}
            ${themes.length > 0 ? `
                <div class="metric">
                    <div class="metric-label">Recurring Themes</div>
                    <ul class="list">
                        ${themes.map((theme) => `<li class="list-item">${theme}</li>`).join("")}
                    </ul>
                </div>
            ` : ""}
            ${topics.length === 0 && themes.length === 0 ? '<p class="no-data">No topics detected yet</p>' : ""}
        `;
        this.topicsContent.innerHTML = html;
    }

    updateAgentPerformance(data) {
        this.analytics.performance.push(data);
        const score = data.performance_score || 0;
        const strengths = data.strengths || [];
        const improvements = data.improvement_areas || [];
        const recommendations = data.recommendations || [];
        const html = `
            <div class="metric">
                <div class="metric-label">Performance Score</div>
                <div class="metric-value positive" style="font-size: 2rem;">${score.toFixed(1)}/10</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${score * 10}%"></div>
                </div>
            </div>
            ${strengths.length > 0 ? `
                <div class="metric">
                    <div class="metric-label">Strengths</div>
                    <ul class="list">
                        ${strengths.map((s) => `<li class="list-item">${s}</li>`).join("")}
                    </ul>
                </div>
            ` : ""}
            ${improvements.length > 0 ? `
                <div class="metric">
                    <div class="metric-label">Areas for Improvement</div>
                    <ul class="list">
                        ${improvements.map((i) => `<li class="list-item">${i}</li>`).join("")}
                    </ul>
                </div>
            ` : ""}
            ${recommendations.length > 0 ? `
                <div class="metric">
                    <div class="metric-label">Recommendations</div>
                    <ul class="list">
                        ${recommendations.map((r) => `<li class="list-item">${r}</li>`).join("")}
                    </ul>
                </div>
            ` : ""}
        `;
        this.performanceContent.innerHTML = html;
    }

    formatSentiment(sentiment) {
        const map = { positive: "Positive", negative: "Negative", neutral: "Neutral", frustrated: "Frustrated", satisfied: "Satisfied" };
        return map[sentiment] || sentiment;
    }

    formatIntent(intent) {
        return intent.split("_").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
    }

    formatCategory(category) {
        return category.charAt(0).toUpperCase() + category.slice(1);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    new VoiceConversationClient();
});
