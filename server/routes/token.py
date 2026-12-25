"""Token generation routes for LiveKit and Anam.ai."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from server.services import LiveKitService, AnamService

router = APIRouter(prefix="/api/token", tags=["tokens"])

# Service instances
livekit_service = LiveKitService()
anam_service = AnamService()


class LiveKitTokenRequest(BaseModel):
    """Request model for LiveKit token generation."""

    room_name: Optional[str] = None
    participant_name: str = "customer"


class LiveKitTokenResponse(BaseModel):
    """Response model for LiveKit token."""

    token: str
    room_name: str
    livekit_url: str


class AnamTokenRequest(BaseModel):
    """Request model for Anam session token."""

    persona_name: str = "Customer Support Agent"
    system_prompt: Optional[str] = None
    avatar_id: Optional[str] = None
    voice_id: Optional[str] = None
    language_code: str = "en"


class AnamTokenResponse(BaseModel):
    """Response model for Anam session token."""

    session_token: str
    persona_config: dict


@router.post("/livekit", response_model=LiveKitTokenResponse)
async def get_livekit_token(request: LiveKitTokenRequest):
    """
    Generate a LiveKit access token for a participant.

    This token allows the client to connect to a LiveKit room
    where the AI agent will also join.
    """
    try:
        room_name = request.room_name or livekit_service.generate_room_name()
        token = livekit_service.generate_token(
            room_name=room_name,
            participant_name=request.participant_name,
        )

        from config import settings

        return LiveKitTokenResponse(
            token=token,
            room_name=room_name,
            livekit_url=settings.livekit_url,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/anam", response_model=AnamTokenResponse)
async def get_anam_token(request: AnamTokenRequest):
    """
    Generate an Anam.ai session token for avatar streaming.

    This token allows direct WebRTC connection to Anam's avatar service.
    """
    try:
        from config import settings

        result = await anam_service.create_session_token(
            persona_id=settings.anam_persona_id or None,
            persona_name=request.persona_name,
            system_prompt=request.system_prompt,
            avatar_id=request.avatar_id,
            voice_id=request.voice_id,
            language_code=request.language_code,
        )

        return AnamTokenResponse(
            session_token=result["sessionToken"],
            persona_config=result["personaConfig"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/avatars")
async def list_avatars():
    """List available Anam avatars."""
    try:
        avatars = await anam_service.list_avatars()
        return {"avatars": avatars}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/voices")
async def list_voices():
    """List available Anam voices."""
    try:
        voices = await anam_service.list_voices()
        return {"voices": voices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
