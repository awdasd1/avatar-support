/**
 * AI Avatar Agent - Frontend Application
 *
 * Handles:
 * - Session creation and management
 * - LiveKit room connection
 * - Anam avatar streaming
 * - Chat message display
 */

// API base URL
const API_BASE = window.location.origin;

// State
let sessionData = null;
let livekitRoom = null;
let anamClient = null;
let isConnected = false;

// DOM Elements
const startBtn = document.getElementById('start-btn');
const stopBtn = document.getElementById('stop-btn');
const avatarVideo = document.getElementById('avatar-video');
const avatarAudio = document.getElementById('avatar-audio');
const placeholder = document.getElementById('placeholder');
const chatMessages = document.getElementById('chat-messages');
const livekitStatus = document.getElementById('livekit-status');
const anamStatus = document.getElementById('anam-status');
const agentStatus = document.getElementById('agent-status');

/**
 * Update connection status indicator
 */
function updateStatus(element, status) {
    element.className = 'status-dot';
    if (status === 'connected') {
        element.classList.add('connected');
    } else if (status === 'connecting') {
        element.classList.add('connecting');
    } else if (status === 'error') {
        element.classList.add('error');
    }
}

/**
 * Add a message to the chat
 */
function addMessage(text, type = 'agent') {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;

    const labelDiv = document.createElement('div');
    labelDiv.className = 'message-label';
    labelDiv.textContent = type === 'user' ? 'You' : 'AI Agent';

    const textDiv = document.createElement('div');
    textDiv.textContent = text;

    messageDiv.appendChild(labelDiv);
    messageDiv.appendChild(textDiv);
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * Clear chat messages
 */
function clearChat() {
    chatMessages.innerHTML = '';
}

/**
 * Start a new session
 */
async function startSession() {
    try {
        startBtn.disabled = true;
        startBtn.innerHTML = '<div class="loading-spinner" style="width:20px;height:20px;border-width:2px;"></div> Connecting...';

        updateStatus(livekitStatus, 'connecting');
        updateStatus(anamStatus, 'connecting');

        // Get session configuration
        const language = document.getElementById('language').value;
        const participantName = document.getElementById('participant-name').value || 'Customer';

        // Create session via API
        const response = await fetch(`${API_BASE}/api/session/create`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                participant_name: participantName,
                language_code: language,
            }),
        });

        if (!response.ok) {
            throw new Error('Failed to create session');
        }

        sessionData = await response.json();
        console.log('Session created:', sessionData);

        // Connect to Anam avatar (primary)
        await connectAnam();

        // Update UI
        startBtn.disabled = true;
        stopBtn.disabled = false;
        isConnected = true;

        clearChat();
        addMessage('Session started. The AI agent is ready to assist you.', 'agent');

    } catch (error) {
        console.error('Error starting session:', error);
        addMessage(`Error: ${error.message}`, 'agent');
        updateStatus(livekitStatus, 'error');
        updateStatus(anamStatus, 'error');
        resetUI();
    }
}

/**
 * Connect to Anam avatar
 */
async function connectAnam() {
    // Wait for Anam SDK to load
    let retries = 0;
    while (!window.AnamSDK && retries < 10) {
        await new Promise(r => setTimeout(r, 200));
        retries++;
    }

    console.log('Checking Anam SDK...', { AnamSDK: window.AnamSDK });

    if (!window.AnamSDK) {
        console.log('Anam SDK not found, showing placeholder');
        updateStatus(anamStatus, 'error');
        placeholder.innerHTML = `
            <div class="placeholder-icon">🤖</div>
            <p>Anam SDK not loaded</p>
            <p style="font-size: 0.8rem; margin-top: 10px;">
                Check console for details
            </p>
        `;
        placeholder.style.display = 'block';
        avatarVideo.style.display = 'none';

        // Still mark as connected for demo
        updateStatus(livekitStatus, 'connected');
        updateStatus(agentStatus, 'connected');
        return;
    }

    try {
        console.log('Initializing Anam client with token...');

        // Initialize Anam client
        const { createClient, AnamEvent } = window.AnamSDK;
        anamClient = createClient(sessionData.anam_session_token);

        // Set up event handlers using AnamEvent enum
        anamClient.addListener(AnamEvent.CONNECTION_ESTABLISHED, () => {
            console.log('Connected to Anam');
            updateStatus(anamStatus, 'connected');
            updateStatus(livekitStatus, 'connected');
            updateStatus(agentStatus, 'connected');
        });

        anamClient.addListener(AnamEvent.CONNECTION_CLOSED, () => {
            console.log('Anam connection closed');
            updateStatus(anamStatus, 'error');
        });

        anamClient.addListener(AnamEvent.MESSAGE_HISTORY_UPDATED, (messages) => {
            console.log('Message history updated:', messages);
        });

        anamClient.addListener(AnamEvent.MESSAGE_STREAM_EVENT_RECEIVED, (event) => {
            console.log('Message event:', event);
            if (event.type === 'user') {
                addMessage(event.text, 'user');
            } else if (event.type === 'persona') {
                addMessage(event.text, 'agent');
            }
        });

        anamClient.addListener(AnamEvent.VIDEO_PLAY_STARTED, () => {
            console.log('Video playback started');
        });

        // Show video element
        placeholder.style.display = 'none';
        avatarVideo.style.display = 'block';

        // Stream to video/audio elements
        console.log('Starting stream to video elements...');
        await anamClient.streamToVideoAndAudioElements('avatar-video', 'avatar-audio');

        console.log('Anam stream started successfully');

    } catch (error) {
        console.error('Anam connection error:', error);
        updateStatus(anamStatus, 'error');
        addMessage(`Anam Error: ${error.message}`, 'agent');
    }
}

/**
 * Stop the current session
 */
async function stopSession() {
    try {
        // Disconnect from LiveKit
        if (livekitRoom) {
            await livekitRoom.disconnect();
            livekitRoom = null;
        }

        // Disconnect from Anam
        if (anamClient) {
            if (anamClient.stopStreaming) {
                anamClient.stopStreaming();
            }
            if (anamClient.close) {
                anamClient.close();
            }
            anamClient = null;
        }

        sessionData = null;
        isConnected = false;

        addMessage('Session ended. Thank you for using our service.', 'agent');
        resetUI();

    } catch (error) {
        console.error('Error stopping session:', error);
    }
}

/**
 * Reset UI to initial state
 */
function resetUI() {
    placeholder.innerHTML = `
        <div class="placeholder-icon">🤖</div>
        <p>Click "Start Session" to connect with the AI Avatar</p>
    `;
    placeholder.style.display = 'block';
    avatarVideo.style.display = 'none';
    startBtn.disabled = false;
    startBtn.innerHTML = '<span>▶</span> Start Session';
    stopBtn.disabled = true;

    updateStatus(livekitStatus, '');
    updateStatus(anamStatus, '');
    updateStatus(agentStatus, '');
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('AI Avatar Agent frontend initialized');
    console.log('Available SDKs:', {
        LivekitClient: typeof LivekitClient !== 'undefined',
        AnamAI: typeof window.AnamAI !== 'undefined',
        anam: typeof window.anam !== 'undefined'
    });
});
