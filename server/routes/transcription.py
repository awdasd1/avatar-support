"""Transcription routes for Arabic speech-to-text."""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional

from server.services.transcription_service import transcription_service

router = APIRouter(prefix="/api/transcribe", tags=["transcription"])


@router.post("/audio")
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form(default="ar"),
    use_custom: bool = Form(default=False),
):
    """
    Transcribe audio file to Arabic text using Whisper.

    Args:
        audio: Audio file (webm, wav, mp3, etc.)
        language: Language code (default: 'ar' for Arabic)
        use_custom: Use custom Whisper endpoint if available

    Returns:
        Transcribed text
    """
    try:
        audio_data = await audio.read()

        if len(audio_data) == 0:
            raise HTTPException(status_code=400, detail="Empty audio file")

        text = await transcription_service.transcribe(
            audio_data=audio_data,
            language=language,
            filename=audio.filename or "audio.webm",
            use_custom=use_custom,
        )

        if text:
            return {
                "status": "success",
                "text": text,
                "language": language,
            }

        return {
            "status": "error",
            "text": None,
            "message": "Failed to transcribe audio",
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process")
async def transcribe_and_process(
    audio: UploadFile = File(...),
    session_id: str = Form(...),
    user_id: str = Form(default="user"),
    language: str = Form(default="ar"),
):
    """
    Transcribe audio and send to webhook for processing.

    This endpoint:
    1. Transcribes audio to Arabic text using Whisper
    2. Sends the text to n8n webhook
    3. Returns both the transcription and the AI response

    Args:
        audio: Audio file
        session_id: Session identifier
        user_id: User identifier
        language: Language code

    Returns:
        Transcription and webhook response
    """
    from server.services.webhook_service import webhook_service

    try:
        audio_data = await audio.read()

        if len(audio_data) == 0:
            raise HTTPException(status_code=400, detail="Empty audio file")

        # Step 1: Transcribe audio
        text = await transcription_service.transcribe(
            audio_data=audio_data,
            language=language,
            filename=audio.filename or "audio.webm",
        )

        if not text:
            return {
                "status": "transcription_failed",
                "transcription": None,
                "reply": None,
            }

        # Step 2: Send to webhook if enabled
        reply = None
        if webhook_service.enabled:
            response = await webhook_service.on_message_received(
                session_id=session_id,
                user_id=user_id,
                message=text,
                message_type="voice",
            )
            if response:
                reply = response.get("reply") or response.get("response") or response.get("text")

        return {
            "status": "success",
            "transcription": text,
            "reply": reply,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
