"""
Transcription service using Whisper for Arabic speech-to-text.

Supports:
- Replicate (incredibly-fast-whisper) - Recommended
- OpenAI Whisper API
- Self-hosted Whisper
"""

import httpx
import base64
import asyncio
import os
from typing import Optional
from config import settings


class TranscriptionService:
    """Service for transcribing audio to Arabic text using Whisper."""

    # Common Whisper hallucination phrases to filter out
    HALLUCINATION_PHRASES = [
        "اشتركوا في القناة",
        "اشترك في القناة",
        "اشتركوا بالقناة",
        "اشترك بالقناة",
        "لا تنسوا الاشتراك",
        "لا تنسى الاشتراك",
        "فعلوا الجرس",
        "فعل الجرس",
        "شكرا للمشاهدة",
        "شكراً للمشاهدة",
        "thanks for watching",
        "subscribe to the channel",
        "like and subscribe",
        "don't forget to subscribe",
        "مشاهدة ممتعة",
        "السلام عليكم",  # Only filter if it's the ONLY text
    ]

    def _clean_hallucinations(self, text: str) -> str:
        """Remove common Whisper hallucination phrases."""
        if not text:
            return text

        cleaned = text.strip()

        # Check if the entire text is just a hallucination phrase
        for phrase in self.HALLUCINATION_PHRASES:
            if cleaned.lower() == phrase.lower():
                print(f"[Transcribe] Filtered hallucination: '{cleaned}'")
                return ""

        # Remove hallucination phrases from the beginning of text
        for phrase in self.HALLUCINATION_PHRASES:
            if cleaned.lower().startswith(phrase.lower()):
                cleaned = cleaned[len(phrase):].strip()
                # Remove common separators
                if cleaned.startswith((',', '،', '.', '-', '–')):
                    cleaned = cleaned[1:].strip()
                print(f"[Transcribe] Removed prefix hallucination: '{phrase}'")

        return cleaned.strip()

    def __init__(self):
        self.openai_api_key = settings.openai_api_key
        self.replicate_api_token = getattr(settings, 'replicate_api_token', '')
        self.custom_whisper_url = getattr(settings, 'whisper_api_url', '')
        self.default_language = 'ar'  # Arabic

        # Set Replicate token as environment variable for SDK
        if self.replicate_api_token:
            os.environ['REPLICATE_API_TOKEN'] = self.replicate_api_token

    async def transcribe_with_replicate(
        self,
        audio_data: bytes,
        language: str = 'ar',
    ) -> Optional[str]:
        """
        Transcribe audio using Replicate's incredibly-fast-whisper.

        Args:
            audio_data: Raw audio bytes
            language: Language code (default: 'ar' for Arabic)

        Returns:
            Transcribed text or None if failed
        """
        if not self.replicate_api_token:
            print("[Replicate] No API token configured")
            return None

        try:
            import replicate
            print(f"[Replicate] Processing {len(audio_data)} bytes of audio...")

            # Convert to base64 data URI
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            audio_uri = f"data:audio/webm;base64,{audio_base64}"
            print(f"[Replicate] Created data URI, length: {len(audio_uri)}")

            # Run in thread pool to avoid blocking
            def run_replicate():
                print("[Replicate] Calling API...")
                output = replicate.run(
                    "vaibhavs10/incredibly-fast-whisper:3ab86df6c8f54c11309d4d1f930ac292bad43ace52d10c80d87eb258b3c9f79c",
                    input={
                        "task": "transcribe",
                        "audio": audio_uri,
                        "language": language,
                        "batch_size": 64,
                        "timestamp": "chunk",
                        "diarise_audio": False,
                        "condition_on_previous_text": False,  # Reduce hallucinations
                    }
                )
                print(f"[Replicate] API response: {output}")
                return output

            # Run synchronous Replicate SDK in thread pool
            loop = asyncio.get_event_loop()
            output = await loop.run_in_executor(None, run_replicate)

            if output:
                # Output format: {"text": "transcribed text", ...}
                if isinstance(output, dict):
                    text = output.get('text', '').strip()
                    print(f"[Replicate] Raw transcription: {text}")
                    # Clean hallucinations
                    text = self._clean_hallucinations(text)
                    if text:
                        print(f"[Replicate] Cleaned transcription: {text}")
                        return text
                    else:
                        print("[Replicate] Text was only hallucination, discarding")
                        return None
                elif isinstance(output, str):
                    print(f"[Replicate] Raw transcription (str): {output}")
                    text = self._clean_hallucinations(output.strip())
                    if text:
                        return text
                    return None

            print("[Replicate] No output received")
            return None

        except Exception as e:
            print(f"[Replicate] Error: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def transcribe_with_openai(
        self,
        audio_data: bytes,
        language: str = 'ar',
        filename: str = 'audio.webm'
    ) -> Optional[str]:
        """
        Transcribe audio using OpenAI Whisper API.

        Args:
            audio_data: Raw audio bytes
            language: Language code (default: 'ar' for Arabic)
            filename: Audio filename with extension

        Returns:
            Transcribed text or None if failed
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    'https://api.openai.com/v1/audio/transcriptions',
                    headers={
                        'Authorization': f'Bearer {self.openai_api_key}',
                    },
                    files={
                        'file': (filename, audio_data, 'audio/webm'),
                    },
                    data={
                        'model': 'whisper-1',
                        'language': language,
                        'response_format': 'text',
                    },
                    timeout=30.0,
                )

                if response.status_code == 200:
                    text = response.text.strip()
                    print(f"[OpenAI] Raw transcription: {text}")
                    text = self._clean_hallucinations(text)
                    if text:
                        print(f"[OpenAI] Cleaned transcription: {text}")
                        return text
                    print("[OpenAI] Text was only hallucination, discarding")
                    return None

                print(f"OpenAI Whisper error: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            print(f"Transcription error: {e}")
            return None

    async def transcribe_with_custom_whisper(
        self,
        audio_data: bytes,
        language: str = 'ar',
    ) -> Optional[str]:
        """
        Transcribe audio using custom Whisper endpoint.

        For incredibly-fast-whisper or similar services.

        Args:
            audio_data: Raw audio bytes
            language: Language code

        Returns:
            Transcribed text or None if failed
        """
        if not self.custom_whisper_url:
            return None

        try:
            # Convert to base64 for JSON transport
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.custom_whisper_url,
                    json={
                        'audio': audio_base64,
                        'language': language,
                        'task': 'transcribe',
                    },
                    timeout=30.0,
                )

                if response.status_code == 200:
                    result = response.json()
                    return result.get('text', '').strip()

                return None

        except Exception as e:
            print(f"Custom Whisper error: {e}")
            return None

    async def transcribe(
        self,
        audio_data: bytes,
        language: str = 'ar',
        filename: str = 'audio.webm',
        use_custom: bool = False,
    ) -> tuple[Optional[str], str]:
        """
        Transcribe audio to text.

        Priority order:
        1. Replicate (if REPLICATE_API_TOKEN is set)
        2. Custom Whisper (if WHISPER_API_URL is set)
        3. OpenAI Whisper (fallback)

        Args:
            audio_data: Raw audio bytes
            language: Language code (default: 'ar' for Arabic)
            filename: Audio filename
            use_custom: Use custom Whisper endpoint if available

        Returns:
            Tuple of (transcribed text or None, error message)
        """
        errors = []

        # Try Replicate first (fastest)
        if self.replicate_api_token and self.replicate_api_token != "r8_YOUR_TOKEN_HERE":
            print(f"[Transcribe] Trying Replicate...")
            result = await self.transcribe_with_replicate(audio_data, language)
            if result:
                return result, ""
            errors.append("Replicate failed")
        else:
            print(f"[Transcribe] Replicate token not configured or is placeholder")
            errors.append("Replicate not configured")

        # Try custom Whisper if available
        if use_custom and self.custom_whisper_url:
            print(f"[Transcribe] Trying Custom Whisper...")
            result = await self.transcribe_with_custom_whisper(audio_data, language)
            if result:
                return result, ""
            errors.append("Custom Whisper failed")

        # Fall back to OpenAI Whisper
        if self.openai_api_key:
            print(f"[Transcribe] Trying OpenAI Whisper...")
            result = await self.transcribe_with_openai(audio_data, language, filename)
            if result:
                return result, ""
            errors.append("OpenAI Whisper failed")
        else:
            errors.append("OpenAI not configured")

        error_msg = " | ".join(errors)
        print(f"[Transcribe] All methods failed: {error_msg}")
        return None, error_msg


# Global service instance
transcription_service = TranscriptionService()
