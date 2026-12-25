/**
 * AI Avatar Chat Widget
 * Embed this script to add AI avatar chat to any website
 */
(function() {
    'use strict';

    // Configuration
    const WIDGET_ID = 'ai-avatar-widget';
    const config = window.AvatarWidgetConfig || {};
    const API_URL = config.apiUrl || window.location.origin;
    const POSITION = config.position || 'bottom-right';
    const PRIMARY_COLOR = config.primaryColor || '#6366f1';
    const BUTTON_SIZE = config.buttonSize || '60px';
    const LANGUAGE = config.language || 'ar';

    // Prevent multiple initializations
    if (document.getElementById(WIDGET_ID)) return;

    // Create styles
    const styles = document.createElement('style');
    styles.textContent = `
        #${WIDGET_ID} {
            font-family: 'Cairo', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            direction: rtl;
        }

        #${WIDGET_ID} * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        .avatar-widget-button {
            position: fixed;
            ${POSITION.includes('right') ? 'right: 20px' : 'left: 20px'};
            ${POSITION.includes('bottom') ? 'bottom: 20px' : 'top: 20px'};
            width: ${BUTTON_SIZE};
            height: ${BUTTON_SIZE};
            border-radius: 50%;
            background: linear-gradient(135deg, ${PRIMARY_COLOR}, #8b5cf6);
            border: none;
            cursor: pointer;
            box-shadow: 0 4px 20px rgba(99, 102, 241, 0.4);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 28px;
            transition: all 0.3s ease;
            z-index: 999998;
        }

        .avatar-widget-button:hover {
            transform: scale(1.1);
            box-shadow: 0 6px 30px rgba(99, 102, 241, 0.6);
        }

        .avatar-widget-button.active {
            transform: scale(0.9);
        }

        .avatar-widget-popup {
            position: fixed;
            ${POSITION.includes('right') ? 'right: 20px' : 'left: 20px'};
            ${POSITION.includes('bottom') ? 'bottom: 100px' : 'top: 100px'};
            width: 400px;
            height: 600px;
            max-width: calc(100vw - 40px);
            max-height: calc(100vh - 120px);
            background: linear-gradient(135deg, #0f0f23 0%, #1a1a3e 100%);
            border-radius: 20px;
            box-shadow: 0 25px 50px rgba(0, 0, 0, 0.5);
            overflow: hidden;
            opacity: 0;
            visibility: hidden;
            transform: translateY(20px) scale(0.95);
            transition: all 0.3s ease;
            z-index: 999999;
            display: flex;
            flex-direction: column;
        }

        .avatar-widget-popup.open {
            opacity: 1;
            visibility: visible;
            transform: translateY(0) scale(1);
        }

        .widget-header {
            padding: 15px 20px;
            background: rgba(255,255,255,0.05);
            border-bottom: 1px solid rgba(255,255,255,0.1);
            display: flex;
            align-items: center;
            justify-content: space-between;
            color: white;
        }

        .widget-header-title {
            display: flex;
            align-items: center;
            gap: 10px;
            font-weight: 600;
        }

        .widget-header-icon {
            width: 36px;
            height: 36px;
            background: linear-gradient(135deg, ${PRIMARY_COLOR}, #8b5cf6);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 18px;
        }

        .widget-close-btn {
            background: rgba(255,255,255,0.1);
            border: none;
            width: 32px;
            height: 32px;
            border-radius: 8px;
            cursor: pointer;
            color: white;
            font-size: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: background 0.2s;
        }

        .widget-close-btn:hover {
            background: rgba(255,255,255,0.2);
        }

        .widget-video-container {
            flex: 1;
            position: relative;
            background: #000;
            min-height: 250px;
        }

        .widget-video-container video {
            width: 100%;
            height: 100%;
            object-fit: cover;
        }

        .widget-placeholder {
            position: absolute;
            inset: 0;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            color: white;
            text-align: center;
            padding: 20px;
        }

        .widget-placeholder-icon {
            font-size: 50px;
            margin-bottom: 15px;
        }

        .widget-controls {
            padding: 15px;
            background: rgba(255,255,255,0.03);
            display: flex;
            justify-content: center;
            gap: 10px;
        }

        .widget-control-btn {
            width: 50px;
            height: 50px;
            border-radius: 50%;
            border: none;
            cursor: pointer;
            font-size: 20px;
            transition: all 0.2s;
            background: rgba(255,255,255,0.1);
            color: white;
        }

        .widget-control-btn:hover {
            background: rgba(255,255,255,0.2);
        }

        .widget-control-btn.call-start {
            background: linear-gradient(135deg, #22c55e, #16a34a);
            width: 60px;
            height: 60px;
            font-size: 24px;
        }

        .widget-control-btn.call-end {
            background: linear-gradient(135deg, #ef4444, #dc2626);
            width: 60px;
            height: 60px;
            font-size: 24px;
        }

        .widget-control-btn.muted {
            background: rgba(239, 68, 68, 0.3);
            color: #ef4444;
        }

        .widget-control-btn:disabled {
            opacity: 0.4;
            cursor: not-allowed;
        }

        .widget-status {
            position: absolute;
            top: 10px;
            right: 10px;
            background: rgba(0,0,0,0.6);
            padding: 5px 12px;
            border-radius: 15px;
            font-size: 12px;
            color: white;
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .widget-status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #64748b;
        }

        .widget-status-dot.connected {
            background: #22c55e;
        }

        .widget-status-dot.connecting {
            background: #fbbf24;
            animation: pulse 1.5s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        @media (max-width: 480px) {
            .avatar-widget-popup {
                width: calc(100vw - 20px);
                height: calc(100vh - 100px);
                right: 10px;
                left: 10px;
                bottom: 80px;
            }
            .avatar-widget-button {
                right: 15px;
                bottom: 15px;
            }
        }
    `;
    document.head.appendChild(styles);

    // Load Cairo font
    const fontLink = document.createElement('link');
    fontLink.href = 'https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700&display=swap';
    fontLink.rel = 'stylesheet';
    document.head.appendChild(fontLink);

    // Create widget container
    const widget = document.createElement('div');
    widget.id = WIDGET_ID;
    widget.innerHTML = `
        <button class="avatar-widget-button" id="avatar-widget-btn" title="تحدث مع المساعد الذكي">
            🤖
        </button>
        <div class="avatar-widget-popup" id="avatar-widget-popup">
            <div class="widget-header">
                <div class="widget-header-title">
                    <div class="widget-header-icon">🤖</div>
                    <span>المساعد الذكي</span>
                </div>
                <button class="widget-close-btn" id="widget-close-btn">✕</button>
            </div>
            <div class="widget-video-container">
                <video id="widget-avatar-video" autoplay playsinline></video>
                <audio id="widget-avatar-audio" autoplay></audio>
                <div class="widget-placeholder" id="widget-placeholder">
                    <div class="widget-placeholder-icon">🎭</div>
                    <p>مرحباً! أنا مساعدك الذكي</p>
                    <p style="font-size: 0.85rem; opacity: 0.7; margin-top: 8px;">اضغط على زر الاتصال للبدء</p>
                </div>
                <div class="widget-status" id="widget-status">
                    <span class="widget-status-dot" id="widget-status-dot"></span>
                    <span id="widget-status-text">غير متصل</span>
                </div>
            </div>
            <div class="widget-controls">
                <button class="widget-control-btn" id="widget-mic-btn" disabled>🎤</button>
                <button class="widget-control-btn call-start" id="widget-call-btn">📞</button>
            </div>
        </div>
    `;
    document.body.appendChild(widget);

    // Widget logic
    let anamClient = null;
    let isOpen = false;
    let isConnected = false;
    let isMicMuted = false;

    const widgetBtn = document.getElementById('avatar-widget-btn');
    const popup = document.getElementById('avatar-widget-popup');
    const closeBtn = document.getElementById('widget-close-btn');
    const callBtn = document.getElementById('widget-call-btn');
    const micBtn = document.getElementById('widget-mic-btn');
    const placeholder = document.getElementById('widget-placeholder');
    const statusDot = document.getElementById('widget-status-dot');
    const statusText = document.getElementById('widget-status-text');

    function toggleWidget() {
        isOpen = !isOpen;
        popup.classList.toggle('open', isOpen);
        widgetBtn.classList.toggle('active', isOpen);
        widgetBtn.innerHTML = isOpen ? '✕' : '🤖';
    }

    function updateStatus(status, text) {
        statusDot.className = 'widget-status-dot ' + status;
        statusText.textContent = text;
    }

    async function startCall() {
        try {
            callBtn.disabled = true;
            updateStatus('connecting', 'جاري الاتصال...');

            const response = await fetch(`${API_URL}/api/session/create`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ participant_name: 'Widget User', language_code: LANGUAGE })
            });

            if (!response.ok) {
                let detail = 'Failed to create session';
                try {
                    const err = await response.json();
                    detail = err.detail || detail;
                } catch (_) {}
                throw new Error(detail);
            }
            const sessionData = await response.json();

            // Load Anam SDK dynamically
            if (!window.AnamSDK) {
                const module = await import('https://esm.sh/@anam-ai/js-sdk@latest');
                window.AnamSDK = { createClient: module.createClient, AnamEvent: module.AnamEvent };
            }

            const { createClient, AnamEvent } = window.AnamSDK;
            anamClient = createClient(sessionData.anam_session_token);

            anamClient.addListener(AnamEvent.CONNECTION_ESTABLISHED, () => {
                isConnected = true;
                updateStatus('connected', 'متصل');
                micBtn.disabled = false;
                callBtn.className = 'widget-control-btn call-end';
                callBtn.innerHTML = '📵';
                callBtn.disabled = false;
            });

            anamClient.addListener(AnamEvent.CONNECTION_CLOSED, () => endCall());

            anamClient.addListener(AnamEvent.VIDEO_PLAY_STARTED, () => {
                placeholder.style.display = 'none';
            });

            await anamClient.streamToVideoAndAudioElements('widget-avatar-video', 'widget-avatar-audio');

        } catch (error) {
            console.error('Widget Error:', error);
            updateStatus('', 'خطأ في الاتصال');
            callBtn.disabled = false;
        }
    }

    function endCall() {
        if (anamClient) {
            anamClient.stopStreaming?.();
            anamClient = null;
        }
        isConnected = false;
        isMicMuted = false;
        updateStatus('', 'غير متصل');
        placeholder.style.display = 'flex';
        micBtn.disabled = true;
        micBtn.classList.remove('muted');
        micBtn.innerHTML = '🎤';
        callBtn.className = 'widget-control-btn call-start';
        callBtn.innerHTML = '📞';
        callBtn.disabled = false;
    }

    function toggleMic() {
        if (!isConnected) return;
        isMicMuted = !isMicMuted;
        if (anamClient?.muteInputAudio) anamClient.muteInputAudio(isMicMuted);
        micBtn.classList.toggle('muted', isMicMuted);
        micBtn.innerHTML = isMicMuted ? '🔇' : '🎤';
    }

    // Event listeners
    widgetBtn.addEventListener('click', toggleWidget);
    closeBtn.addEventListener('click', toggleWidget);
    callBtn.addEventListener('click', () => isConnected ? endCall() : startCall());
    micBtn.addEventListener('click', toggleMic);

})();
