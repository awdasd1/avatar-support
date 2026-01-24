"""
FastAPI Server for AI Avatar Agent

Provides REST API endpoints for:
- Token generation (LiveKit and Anam.ai)
- Session management
- Health checks
"""

import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config import settings
from server.routes import token_router, session_router, webhook_router, transcription_router

# Create FastAPI application
app = FastAPI(
    title="AI Avatar Agent API",
    description="Real-time AI Avatar Agent for customer support using LiveKit and Anam.ai",
    version="0.1.0",
)

# Configure CORS - Allow all origins for widget embedding
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(token_router)
app.include_router(session_router)
app.include_router(webhook_router)
app.include_router(transcription_router)

# Serve static files (frontend)
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

    @app.get("/")
    async def serve_frontend():
        """Serve the frontend application."""
        return FileResponse(str(frontend_path / "index.html"))

    @app.get("/widget.js")
    async def serve_widget():
        """Serve the embeddable widget script."""
        return FileResponse(
            str(frontend_path / "widget.js"),
            media_type="application/javascript",
            headers={
                "Access-Control-Allow-Origin": "*",
                "Cache-Control": "public, max-age=3600"
            }
        )


@app.get("/api/info")
async def get_info():
    """Get API information."""
    return {
        "name": "AI Avatar Agent API",
        "version": "0.1.0",
        "description": "Real-time AI Avatar for customer support",
        "endpoints": {
            "create_session": "/api/session/create",
            "livekit_token": "/api/token/livekit",
            "anam_token": "/api/token/anam",
            "list_avatars": "/api/token/avatars",
            "list_voices": "/api/token/voices",
            "health": "/api/session/health",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=True,
    )
