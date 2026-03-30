"""
server.py — FastAPI endpoint that exposes the City Information Agent

This module wraps the ADK agent behind a REST API so it can be deployed
as a microservice (e.g. on Google Cloud Run).

Endpoints:
  POST /query           — Send a user query and get the agent's response.
  GET  /health          — Health-check (for Cloud Run / load balancers).
  GET  /                — Welcome page with basic API docs.

Usage (local):
    uvicorn server:app --reload --port 8000

Usage (Docker / Cloud Run):
    The Dockerfile CMD already calls uvicorn on port 8080.
"""

import os
import uuid
import asyncio
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# ─── Load environment ───────────────────────────────────────────────────────
load_dotenv()

# ─── Import the agent (lazy to allow env vars to be set first) ──────────────

from agent import root_agent  # noqa: E402


# ─── Pydantic schemas ───────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    """Incoming user query."""
    query: str = Field(..., min_length=1, max_length=1000, description="User question about cities or landmarks")
    session_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Session ID for conversation continuity (auto-generated if omitted)",
    )


class QueryResponse(BaseModel):
    """Agent response."""
    session_id: str
    query: str
    response: str
    status: str = "success"


# ─── Application state ──────────────────────────────────────────────────────

APP_NAME = "city_info_agent"
USER_ID = "default_user"

session_service = InMemorySessionService()

runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)


# ─── Helper: run agent and collect response ─────────────────────────────────

async def _run_agent(session_id: str, query: str) -> str:
    """Execute the agent for a single user turn and return the text response."""
    # Ensure session exists
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )
    if session is None:
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=session_id,
        )

    # Build the user message
    user_content = types.Content(
        role="user",
        parts=[types.Part.from_text(text=query)],
    )

    # Run the agent and collect final response
    final_text_parts: list[str] = []
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=user_content,
    ):
        if event.is_final_response():
            for part in event.content.parts:
                if part.text:
                    final_text_parts.append(part.text)

    return "\n".join(final_text_parts) if final_text_parts else "I couldn't generate a response. Please try again."


# ─── Lifespan ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    print("🌍  City Information Agent is starting up …")
    yield
    print("👋  City Information Agent is shutting down.")


# ─── FastAPI app ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="City Information Agent API",
    description=(
        "AI-powered travel assistant that uses Google ADK and MCP to fetch "
        "real-time city & landmark information from Wikipedia."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins for development; restrict in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.get("/", tags=["info"])
async def root():
    """Welcome endpoint with API overview."""
    return {
        "service": "City Information Agent",
        "version": "1.0.0",
        "description": "Ask me about cities, tourist attractions, and famous landmarks!",
        "endpoints": {
            "POST /query": "Send a user query",
            "GET /health": "Health check",
        },
        "example_queries": [
            "Find tourist attractions in Paris",
            "Tell me about the Eiffel Tower",
            "What are famous places in Tokyo?",
            "Give me an overview of Rome",
        ],
    }


@app.get("/health", tags=["info"])
async def health_check():
    """Health-check endpoint for Cloud Run / load balancers."""
    return {"status": "healthy", "service": "city_info_agent"}


@app.post("/query", response_model=QueryResponse, tags=["agent"])
async def query_agent(request: QueryRequest):
    """
    Send a natural-language query to the City Information Agent.

    The agent will call the appropriate MCP tools (Wikipedia-backed)
    and return a well-formatted answer.
    """
    try:
        response_text = await _run_agent(request.session_id, request.query)
        return QueryResponse(
            session_id=request.session_id,
            query=request.query,
            response=response_text,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(exc)}",
        )


# ─── Local entry point ──────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("server:app", host="0.0.0.0", port=port, reload=True)
