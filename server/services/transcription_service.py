"""
Transcription service using Whisper for Arabic speech-to-text.

Supports:
- OpenAI Whisper API
- Self-hosted Whisper (incredibly-fast-whisper, faster-whisper, etc.)
"""

import httpx
import base64
from typing import Optional
from config import settings


class TranscriptionService:
    """Service for transcribing audio to Arabic text using Whisper."""

    def __init__(self):
        self.openai_api_key = settings.openai_api_key
        # Custom Whisper endpoint (e.g., incredibly-fast-whisper)
        self.custom_whisper_url = getattr(settings, 'whisper_api_url', '')
        self.default_language = 'ar'  # Arabic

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
                    return response.text.strip()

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
    ) -> Optional[str]:
        """
        Transcribe audio to text.

        Args:
            audio_data: Raw audio bytes
            language: Language code (default: 'ar' for Arabic)
            filename: Audio filename
            use_custom: Use custom Whisper endpoint if available

        Returns:
            Transcribed text or None if failed
        """
        # Try custom Whisper first if requested and available
        if use_custom and self.custom_whisper_url:
            result = await self.transcribe_with_custom_whisper(audio_data, language)
            if result:
                return result

        # Fall back to OpenAI Whisper
        return await self.transcribe_with_openai(audio_data, language, filename)


# Global service instance
transcription_service = TranscriptionService()
