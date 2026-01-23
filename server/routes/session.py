"""Session management routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from server.services import LiveKitService, AnamService

router = APIRouter(prefix="/api/session", tags=["sessions"])

# Service instances
livekit_service = LiveKitService()
anam_service = AnamService()


class CreateSessionRequest(BaseModel):
    """Request model for creating a complete session."""

    participant_name: str = "customer"
    language_code: str = "en"
    system_prompt: Optional[str] = None
    avatar_id: Optional[str] = None
    voice_id: Optional[str] = None


class CreateSessionResponse(BaseModel):
    """Response model with all tokens needed to start a session."""

    livekit_token: str
    livekit_url: str
    room_name: str
    anam_session_token: str
    persona_config: dict


@router.post("/create", response_model=CreateSessionResponse)
async def create_session(request: CreateSessionRequest):
    """
    Create a complete session with both LiveKit and Anam tokens.

    This endpoint generates all the tokens needed for a client to:
    1. Connect to a LiveKit room
    2. Stream the Anam avatar

    The AI agent will automatically join the room when a participant connects.
    """
    try:
        from config import settings

        # Generate room name
        room_name = livekit_service.generate_room_name()

        # Generate LiveKit token
        livekit_token = livekit_service.generate_token(
            room_name=room_name,
            participant_name=request.participant_name,
        )

        # Generate Anam session token - use persona_id if configured
        anam_result = await anam_service.create_session_token(
            persona_id=settings.anam_persona_id if settings.anam_persona_id else None,
            persona_name="Customer Support Agent",
            system_prompt=request.system_prompt,
            avatar_id=request.avatar_id,
            voice_id=request.voice_id,
            language_code=request.language_code,
        )

        return CreateSessionResponse(
            livekit_token=livekit_token,
            livekit_url=settings.livekit_url,
            room_name=room_name,
            anam_session_token=anam_result["sessionToken"],
            persona_config=anam_result["personaConfig"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "anam-avatar-agent"}
