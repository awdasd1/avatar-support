"""
Real-time AI Avatar Agent using LiveKit and Anam.ai

This agent handles customer support queries using:
- LiveKit for real-time audio/video communication
- Anam.ai for avatar visualization
- OpenAI GPT-4 for conversation intelligence
"""

import os
from dotenv import load_dotenv

from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io
from livekit.plugins import openai, noise_cancellation, silero, anam
from livekit.plugins.turn_detector.multilingual import MultilingualModel

# Load environment variables
load_dotenv()


class CustomerSupportAgent(Agent):
    """AI Agent for handling customer support queries."""

    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a helpful and friendly AI customer support assistant.

Your role is to:
- Answer customer questions clearly and concisely
- Provide accurate information about products and services
- Help resolve customer issues efficiently
- Maintain a professional yet warm tone

Guidelines:
- Keep responses brief and to the point (suitable for voice)
- Avoid complex formatting, emojis, or special characters
- If you don't know something, be honest about it
- Always be polite and patient with customers
- Speak in the same language the customer uses

You are represented by a visual avatar, so be natural and conversational.""",
        )


# Create the agent server
server = AgentServer()


@server.rtc_session()
async def customer_support_session(ctx: agents.JobContext):
    """Handle an incoming customer support session."""

    # Create the AI session with STT-LLM-TTS pipeline
    session = AgentSession(
        # Speech-to-Text configuration
        stt=openai.STT(
            model="whisper-1",
            language="ar",  # Arabic - change as needed
        ),
        # Language Model
        llm=openai.LLM(
            model="gpt-4o",
            temperature=0.7,
        ),
        # Text-to-Speech
        tts=openai.TTS(
            model="tts-1",
            voice="nova",  # Options: alloy, echo, fable, onyx, nova, shimmer
        ),
        # Voice Activity Detection
        vad=silero.VAD.load(),
        # Turn detection for natural conversation flow
        turn_detection=MultilingualModel(),
    )

    # Initialize Anam Avatar
    avatar = anam.AvatarSession(
        persona_config=anam.PersonaConfig(
            name="Customer Support Avatar",
            avatarId=os.getenv("ANAM_AVATAR_ID", "30fa96d0-26c4-4e55-94a0-517025942e18"),
        )
    )

    # Start the avatar session
    await avatar.start(session, room=ctx.room)

    # Start the agent session
    await session.start(
        room=ctx.room,
        agent=CustomerSupportAgent(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                # Apply noise cancellation based on participant type
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    # Send initial greeting
    await session.generate_reply(
        instructions="Greet the customer warmly and ask how you can help them today. Keep it brief and friendly."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)
