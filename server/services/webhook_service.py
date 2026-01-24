"""Webhook service for external integrations (n8n, Make, Zapier, etc.)."""

import httpx
import hashlib
import hmac
import json
from datetime import datetime
from typing import Optional, Any
from enum import Enum

from config import settings


class WebhookEvent(str, Enum):
    """Webhook event types."""
    SESSION_STARTED = "session.started"
    SESSION_ENDED = "session.ended"
    MESSAGE_RECEIVED = "message.received"
    MESSAGE_SENT = "message.sent"
    USER_CONNECTED = "user.connected"
    USER_DISCONNECTED = "user.disconnected"


class WebhookService:
    """Service for sending webhook events to external services."""

    def __init__(self):
        self.webhook_url = settings.webhook_url
        self.webhook_secret = settings.webhook_secret
        self.enabled = settings.webhook_enabled and bool(self.webhook_url)

    def _generate_signature(self, payload: str) -> str:
        """Generate HMAC signature for webhook payload."""
        if not self.webhook_secret:
            return ""
        return hmac.new(
            self.webhook_secret.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()

    async def send_event(
        self,
        event_type: WebhookEvent,
        data: dict[str, Any],
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Optional[dict]:
        """
        Send webhook event to configured URL.

        Args:
            event_type: Type of event (from WebhookEvent enum)
            data: Event data payload
            session_id: Optional session identifier
            user_id: Optional user identifier

        Returns:
            Response data from webhook endpoint, or None if disabled/failed
        """
        if not self.enabled:
            return None

        payload = {
            "event": event_type.value,
            "timestamp": datetime.utcnow().isoformat(),
            "session_id": session_id,
            "user_id": user_id,
            "data": data,
        }

        payload_json = json.dumps(payload, ensure_ascii=False)
        signature = self._generate_signature(payload_json)

        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Signature": signature,
            "X-Webhook-Event": event_type.value,
        }

        try:
            print(f"[Webhook] Sending to: {self.webhook_url}")
            print(f"[Webhook] Payload: {payload}")

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    content=payload_json,
                    headers=headers,
                    timeout=30.0,  # Increased timeout for n8n
                )

                print(f"[Webhook] Response status: {response.status_code}")
                print(f"[Webhook] Response text: {response.text[:500] if response.text else 'empty'}")

                if response.status_code == 200:
                    try:
                        result = response.json()
                        print(f"[Webhook] Parsed JSON: {type(result)} - {str(result)[:200]}")
                        return result
                    except Exception as e:
                        print(f"[Webhook] JSON parse error: {e}")
                        return {"status": "ok", "raw": response.text}

                print(f"[Webhook] Non-200 status: {response.status_code}")
                return None

        except Exception as e:
            print(f"[Webhook] Error: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def on_session_started(
        self,
        session_id: str,
        user_id: str,
        metadata: Optional[dict] = None
    ) -> Optional[dict]:
        """Send session started event."""
        return await self.send_event(
            WebhookEvent.SESSION_STARTED,
            {"metadata": metadata or {}},
            session_id=session_id,
            user_id=user_id,
        )

    async def on_session_ended(
        self,
        session_id: str,
        user_id: str,
        duration_seconds: int,
        message_count: int,
    ) -> Optional[dict]:
        """Send session ended event."""
        return await self.send_event(
            WebhookEvent.SESSION_ENDED,
            {
                "duration_seconds": duration_seconds,
                "message_count": message_count,
            },
            session_id=session_id,
            user_id=user_id,
        )

    async def on_message_received(
        self,
        session_id: str,
        user_id: str,
        message: str,
        message_type: str = "text",
        message_number: int = 1,
    ) -> Optional[dict]:
        """
        Send message received event (user sent a message).

        Returns response from n8n which can include custom reply.

        Args:
            session_id: Unique session identifier (same for entire conversation)
            user_id: User identifier
            message: The transcribed user message
            message_type: Type of message (text/voice)
            message_number: Sequential message number in this session
        """
        return await self.send_event(
            WebhookEvent.MESSAGE_RECEIVED,
            {
                "message": message,
                "message_type": message_type,
                "message_number": message_number,
                "direction": "incoming",
            },
            session_id=session_id,
            user_id=user_id,
        )

    async def on_message_sent(
        self,
        session_id: str,
        user_id: str,
        message: str,
    ) -> Optional[dict]:
        """Send message sent event (avatar sent a message)."""
        return await self.send_event(
            WebhookEvent.MESSAGE_SENT,
            {
                "message": message,
                "direction": "outgoing",
            },
            session_id=session_id,
            user_id=user_id,
        )


# Global service instance
webhook_service = WebhookService()
