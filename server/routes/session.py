"""Session management routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from server.services import AnamService

router = APIRouter(prefix="/api/session", tags=["sessions"])

anam_service = AnamService()


class CreateSessionRequest(BaseModel):
    """Request model for creating a complete session."""

    participant_name: str = "customer"
    language_code: str = "ar"
    system_prompt: Optional[str] = None
    avatar_id: Optional[str] = None
    voice_id: Optional[str] = None


class CreateSessionResponse(BaseModel):
    """Response model with the Anam token needed to start a session."""

    anam_session_token: str
    persona_config: dict
    livekit_token: str = ""
    livekit_url: str = ""
    room_name: str = ""


@router.post("/create", response_model=CreateSessionResponse)
async def create_session(request: CreateSessionRequest):
    """
    Create an Anam session for the configured Lab persona.

    The browser uses the returned session token to stream the avatar
    and talk to it directly through Anam.
    """
    try:
        from config import settings

        if not settings.anam_api_key:
            raise HTTPException(status_code=500, detail="ANAM_API_KEY is not configured")

        persona_id = settings.anam_persona_id or None
        anam_result = await anam_service.create_session_token(
            persona_id=persona_id,
            persona_name="Gabriel",
            system_prompt=request.system_prompt,
            avatar_id=request.avatar_id,
            voice_id=request.voice_id,
            language_code=request.language_code,
        )

        if not anam_result.get("sessionToken"):
            raise HTTPException(status_code=500, detail="Anam did not return a session token")

        return CreateSessionResponse(
            anam_session_token=anam_result["sessionToken"],
            persona_config=anam_result["personaConfig"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    from config import settings

    return {
        "status": "healthy",
        "service": "anam-avatar-agent",
        "anam_configured": bool(settings.anam_api_key),
        "persona_id": settings.anam_persona_id,
    }
