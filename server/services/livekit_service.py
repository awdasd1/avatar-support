"""LiveKit service for generating access tokens."""

import time
from datetime import timedelta
from livekit import api

from config import settings


class LiveKitService:
    """Service for LiveKit token generation and room management."""

    def __init__(self):
        self.api_key = settings.livekit_api_key
        self.api_secret = settings.livekit_api_secret
        self.url = settings.livekit_url

    def generate_token(
        self,
        room_name: str,
        participant_name: str,
        can_publish: bool = True,
        can_subscribe: bool = True,
        ttl: int = 3600,
    ) -> str:
        """
        Generate a LiveKit access token for a participant.

        Args:
            room_name: Name of the room to join
            participant_name: Display name for the participant
            can_publish: Whether participant can publish audio/video
            can_subscribe: Whether participant can subscribe to others
            ttl: Token time-to-live in seconds

        Returns:
            JWT access token string
        """
        token = api.AccessToken(self.api_key, self.api_secret)
        token.with_identity(participant_name)
        token.with_name(participant_name)
        token.with_ttl(timedelta(seconds=ttl))

        # Set room permissions
        token.with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=can_publish,
                can_subscribe=can_subscribe,
                can_publish_data=True,
            )
        )

        return token.to_jwt()

    def generate_room_name(self, prefix: str = "support") -> str:
        """Generate a unique room name."""
        timestamp = int(time.time() * 1000)
        return f"{prefix}-{timestamp}"
