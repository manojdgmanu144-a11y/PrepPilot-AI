"""
PrepPilot AI – FastAPI application entry point.

Start the server:
    uvicorn app.main:app --reload --port 8000
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import init_db
from app.api.v1.router import router as v1_router

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s – %(message)s",
)
logger = logging.getLogger("preppilot")

settings = get_settings()


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────
    logger.info("PrepPilot AI backend starting …")

    if settings.ai_mock_mode:
        logger.warning(
            "⚠️  AI_MOCK_MODE=true — All AI responses are static mocks. "
            "Set AI_MOCK_MODE=false and configure IBM credentials for real responses."
        )
    elif settings.watsonx_configured:
        logger.info("✅  IBM watsonx.ai credentials detected.")
    else:
        logger.warning(
            "⚠️  IBM credentials not configured and AI_MOCK_MODE=false. "
            "AI endpoints will return errors. Set WATSONX_API_KEY and WATSONX_PROJECT_ID."
        )

    await init_db()
    logger.info("✅  Database tables created / verified.")

    yield  # Application is running

    # ── Shutdown ─────────────────────────────────────────────────────────
    logger.info("PrepPilot AI backend shutting down.")


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title="PrepPilot AI",
    description=(
        "Agentic RAG-based intelligent interview trainer. "
        "Powered by IBM Granite via watsonx.ai."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global exception handler
# ---------------------------------------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled exception on %s: %s", request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred. Please try again.",
        },
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
app.include_router(v1_router)


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {
        "service": "PrepPilot AI Backend",
        "version": "0.1.0",
        "docs": "/docs",
    }
