"""
Transcription service using Whisper for Arabic speech-to-text.

Supports:
- Replicate (incredibly-fast-whisper) - Recommended
- OpenAI Whisper API
- Self-hosted Whisper
"""

import httpx
import base64
from typing import Optional
from config import settings


class TranscriptionService:
    """Service for transcribing audio to Arabic text using Whisper."""

    def __init__(self):
        self.openai_api_key = settings.openai_api_key
        self.replicate_api_token = getattr(settings, 'replicate_api_token', '')
        self.custom_whisper_url = getattr(settings, 'whisper_api_url', '')
        self.default_language = 'ar'  # Arabic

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
            return None

        try:
            # Convert to base64 data URI
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            audio_uri = f"data:audio/webm;base64,{audio_base64}"

            async with httpx.AsyncClient() as client:
                # Create prediction
                response = await client.post(
                    'https://api.replicate.com/v1/predictions',
                    headers={
                        'Authorization': f'Token {self.replicate_api_token}',
                        'Content-Type': 'application/json',
                    },
                    json={
                        'version': 'vaibhavs10/incredibly-fast-whisper:3ab86df6c8f54c11309d4d1f930ac292bad43ace52d10c80d87eb258b3c9f79c',
                        'input': {
                            'audio': audio_uri,
                            'language': language,
                            'task': 'transcribe',
                            'batch_size': 64,
                        }
                    },
                    timeout=30.0,
                )

                if response.status_code != 201:
                    print(f"Replicate create error: {response.status_code} - {response.text}")
                    return None

                prediction = response.json()
                prediction_id = prediction.get('id')

                # Poll for result
                for _ in range(30):  # Max 30 seconds
                    await asyncio.sleep(1)

                    status_response = await client.get(
                        f'https://api.replicate.com/v1/predictions/{prediction_id}',
                        headers={
                            'Authorization': f'Token {self.replicate_api_token}',
                        },
                        timeout=10.0,
                    )

                    if status_response.status_code != 200:
                        continue

                    result = status_response.json()
                    status = result.get('status')

                    if status == 'succeeded':
                        output = result.get('output', {})
                        return output.get('text', '').strip()
                    elif status == 'failed':
                        print(f"Replicate prediction failed: {result.get('error')}")
                        return None

                return None

        except Exception as e:
            print(f"Replicate Whisper error: {e}")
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
            Transcribed text or None if failed
        """
        # Try Replicate first (fastest)
        if self.replicate_api_token:
            result = await self.transcribe_with_replicate(audio_data, language)
            if result:
                return result

        # Try custom Whisper if available
        if use_custom and self.custom_whisper_url:
            result = await self.transcribe_with_custom_whisper(audio_data, language)
            if result:
                return result

        # Fall back to OpenAI Whisper
        return await self.transcribe_with_openai(audio_data, language, filename)


# Import asyncio for Replicate polling
import asyncio

# Global service instance
transcription_service = TranscriptionService()
