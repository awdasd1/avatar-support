"""Anam.ai service for session token generation."""

import httpx
from typing import Optional

from config import settings


class AnamService:
    """Service for Anam.ai API interactions."""

    BASE_URL = "https://api.anam.ai/v1"

    def __init__(self):
        self.api_key = settings.anam_api_key
        self.default_avatar_id = settings.anam_avatar_id
        self.default_voice_id = settings.anam_voice_id

    async def create_session_token(
        self,
        persona_id: Optional[str] = None,
        persona_name: str = "Customer Support Agent",
        system_prompt: Optional[str] = None,
        avatar_id: Optional[str] = None,
        voice_id: Optional[str] = None,
        language_code: str = "en",
        max_session_length: int = 1800,
    ) -> dict:
        """
        Create a session token for Anam.ai avatar streaming.

        Args:
            persona_id: Existing Persona ID (if provided, uses this instead of creating new config)
            persona_name: Name of the persona
            system_prompt: Custom system prompt for the persona
            avatar_id: Anam avatar ID (uses default if not provided)
            voice_id: Anam voice ID (uses default if not provided)
            language_code: Language code (e.g., 'en', 'ar', 'es')
            max_session_length: Maximum session length in seconds

        Returns:
            Dictionary containing session token and configuration
        """
        if not self.api_key:
            raise ValueError("ANAM_API_KEY is not configured")

        # Use existing Persona ID if provided
        if persona_id:
            request_body = {"personaConfig": {"personaId": persona_id}}
            persona_config = {"personaId": persona_id}
        else:
            if system_prompt is None:
                system_prompt = """You are a helpful and friendly AI customer support assistant.
                Answer questions clearly and concisely. Be professional yet warm.
                Always be polite and patient with customers."""

            persona_config = {
                "name": persona_name,
                "avatarId": avatar_id or self.default_avatar_id,
                "voiceId": voice_id or self.default_voice_id,
                "llmId": "0934d97d-0c3a-4f33-91b0-5e136a0ef466",  # GPT-4.1 Mini
                "systemPrompt": system_prompt,
                "languageCode": language_code,
                "skipGreeting": False,
                "maxSessionLengthSeconds": max_session_length,
            }
            request_body = {"personaConfig": persona_config}

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/auth/session-token",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
                json=request_body,
                timeout=30.0,
            )

            response.raise_for_status()
            data = response.json()

            return {
                "sessionToken": data.get("sessionToken"),
                "personaConfig": persona_config,
            }

    async def list_avatars(self) -> list:
        """
        List available avatars from Anam.ai.

        Returns:
            List of available avatars
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/avatars",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                },
                timeout=30.0,
            )

            response.raise_for_status()
            return response.json()

    async def list_voices(self) -> list:
        """
        List available voices from Anam.ai.

        Returns:
            List of available voices
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/voices",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                },
                timeout=30.0,
            )

            response.raise_for_status()
            return response.json()
