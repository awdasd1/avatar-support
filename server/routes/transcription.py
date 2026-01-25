"""Transcription routes for Arabic speech-to-text."""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional

from server.services.transcription_service import transcription_service
from config import settings

router = APIRouter(prefix="/api/transcribe", tags=["transcription"])


@router.get("/status")
async def transcription_status():
    """Check transcription service status and configuration."""
    return {
        "status": "ok",
        "replicate_configured": bool(settings.replicate_api_token),
        "replicate_token_preview": settings.replicate_api_token[:10] + "..." if settings.replicate_api_token else None,
        "openai_configured": bool(settings.openai_api_key),
        "whisper_url_configured": bool(getattr(settings, 'whisper_api_url', '')),
        "webhook_enabled": getattr(settings, 'webhook_enabled', False),
    }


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

        text, error_detail = await transcription_service.transcribe(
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
            "message": f"Failed to transcribe audio ({error_detail})",
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process")
async def transcribe_and_process(
    audio: UploadFile = File(...),
    session_id: str = Form(...),
    user_id: str = Form(default="user"),
    language: str = Form(default="ar"),
    message_number: int = Form(default=1),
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
    from config import settings

    try:
        audio_data = await audio.read()
        print(f"[Transcribe] Received audio: {len(audio_data)} bytes, language: {language}")

        if len(audio_data) == 0:
            return {
                "status": "error",
                "error": "ملف صوتي فارغ",
                "transcription": None,
                "reply": None,
            }

        if len(audio_data) < 1000:
            return {
                "status": "error",
                "error": "ملف صوتي قصير جداً",
                "transcription": None,
                "reply": None,
            }

        # Check Replicate token
        if settings.replicate_api_token:
            print(f"[Transcribe] Using Replicate (token starts with: {settings.replicate_api_token[:10]}...)")
        else:
            print("[Transcribe] No Replicate token, falling back to OpenAI")

        # Step 1: Transcribe audio
        text, error_detail = await transcription_service.transcribe(
            audio_data=audio_data,
            language=language,
            filename=audio.filename or "audio.webm",
        )

        print(f"[Transcribe] Result: {text}, Error: {error_detail}")

        if not text:
            return {
                "status": "transcription_failed",
                "error": f"فشل في تحويل الصوت إلى نص ({error_detail})",
                "transcription": None,
                "reply": None,
            }

        # Step 2: Send to webhook if enabled
        reply = None
        if webhook_service.enabled:
            print(f"[Transcribe] Sending message #{message_number} to webhook (session: {session_id}): {text}")
            response = await webhook_service.on_message_received(
                session_id=session_id,
                user_id=user_id,
                message=text,
                message_type="voice",
                message_number=message_number,
            )
            print(f"[Transcribe] Raw webhook response: {response}")

            if response:
                # Handle n8n array response format: [{"reply": "..."}]
                if isinstance(response, list) and len(response) > 0:
                    response = response[0]  # Get first element
                    print(f"[Transcribe] Extracted from array: {response}")

                # Extract reply from various possible keys
                if isinstance(response, dict):
                    reply = response.get("reply") or response.get("response") or response.get("text") or response.get("output")
                elif isinstance(response, str):
                    reply = response

                print(f"[Transcribe] Final reply: {reply[:100] if reply else None}...")

        return {
            "status": "success",
            "transcription": text,
            "reply": reply,
        }

    except Exception as e:
        print(f"[Transcribe] Error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "error": str(e),
            "transcription": None,
            "reply": None,
        }
