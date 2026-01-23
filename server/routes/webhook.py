"""Webhook routes for external integrations."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio

from server.services.webhook_service import webhook_service, WebhookEvent

router = APIRouter(prefix="/api/webhook", tags=["webhooks"])

# Store for active sessions and their message queues
active_sessions: Dict[str, asyncio.Queue] = {}


class WebhookMessageRequest(BaseModel):
    """Request model for sending message via webhook."""
    session_id: str
    user_id: str
    message: str
    message_type: str = "text"


class WebhookEventRequest(BaseModel):
    """Request model for webhook events."""
    session_id: str
    user_id: str
    event_type: str
    data: Optional[Dict[str, Any]] = None


class N8nResponseModel(BaseModel):
    """Model for n8n webhook response."""
    reply: Optional[str] = None
    action: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


@router.post("/message")
async def send_message_to_webhook(request: WebhookMessageRequest):
    """
    Send a user message to the configured webhook (n8n).
    
    This endpoint is called when a user sends a message.
    The webhook can return a custom response.
    """
    if not webhook_service.enabled:
        return {"status": "webhook_disabled", "message": "Webhook not configured"}

    response = await webhook_service.on_message_received(
        session_id=request.session_id,
        user_id=request.user_id,
        message=request.message,
        message_type=request.message_type,
    )

    if response:
        return {
            "status": "sent",
            "webhook_response": response,
        }

    return {"status": "sent", "webhook_response": None}


@router.post("/session/start")
async def notify_session_start(session_id: str, user_id: str, metadata: Optional[Dict] = None):
    """Notify webhook that a session has started."""
    if not webhook_service.enabled:
        return {"status": "webhook_disabled"}

    # Create message queue for this session
    active_sessions[session_id] = asyncio.Queue()

    response = await webhook_service.on_session_started(
        session_id=session_id,
        user_id=user_id,
        metadata=metadata,
    )

    return {"status": "notified", "response": response}


@router.post("/session/end")
async def notify_session_end(
    session_id: str,
    user_id: str,
    duration_seconds: int = 0,
    message_count: int = 0,
):
    """Notify webhook that a session has ended."""
    # Clean up session queue
    if session_id in active_sessions:
        del active_sessions[session_id]

    if not webhook_service.enabled:
        return {"status": "webhook_disabled"}

    response = await webhook_service.on_session_ended(
        session_id=session_id,
        user_id=user_id,
        duration_seconds=duration_seconds,
        message_count=message_count,
    )

    return {"status": "notified", "response": response}


@router.post("/incoming")
async def receive_webhook(request: Request):
    """
    Receive incoming webhook from n8n.
    
    n8n can call this endpoint to send messages or commands
    to active sessions.
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    session_id = body.get("session_id")
    action = body.get("action", "message")
    data = body.get("data", {})

    if not session_id:
        raise HTTPException(status_code=400, detail="session_id required")

    if session_id not in active_sessions:
        return {"status": "session_not_found", "session_id": session_id}

    # Queue the message/action for the session
    await active_sessions[session_id].put({
        "action": action,
        "data": data,
    })

    return {"status": "queued", "session_id": session_id}


class ProcessMessageRequest(BaseModel):
    """Request model for processing a message through n8n."""
    message: str
    session_id: str
    user_id: str = "user"


@router.post("/process")
async def process_message_through_webhook(request: ProcessMessageRequest):
    """
    Process a user message through n8n webhook.

    This endpoint:
    1. Sends the user message to n8n
    2. Waits for n8n response
    3. Returns the reply for the avatar to speak

    n8n should return: {"reply": "text for avatar to speak"}
    """
    if not webhook_service.enabled:
        return {
            "status": "webhook_disabled",
            "reply": None,
            "message": "Webhook not configured. Using Anam's built-in LLM."
        }

    try:
        response = await webhook_service.on_message_received(
            session_id=request.session_id,
            user_id=request.user_id,
            message=request.message,
            message_type="text",
        )

        if response:
            # n8n should return {"reply": "..."} or {"response": "..."}
            reply = response.get("reply") or response.get("response") or response.get("text")
            return {
                "status": "success",
                "reply": reply,
                "raw_response": response,
            }

        return {
            "status": "no_response",
            "reply": None,
        }

    except Exception as e:
        return {
            "status": "error",
            "reply": None,
            "error": str(e),
        }


@router.get("/status")
async def webhook_status():
    """Check webhook configuration status."""
    return {
        "enabled": webhook_service.enabled,
        "url_configured": bool(webhook_service.webhook_url),
        "active_sessions": len(active_sessions),
    }
