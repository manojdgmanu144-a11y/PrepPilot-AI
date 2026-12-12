"""
PrepPilot AI - FastAPI application entry point.
Serves the React frontend and backend APIs from one application.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

from app.config import get_settings
from app.database import init_db
from app.api.v1.router import router as v1_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s - %(message)s",
)

logger = logging.getLogger("preppilot")
settings = get_settings()

BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL_FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
DOCKER_FRONTEND_DIST = BASE_DIR / "frontend" / "dist"

FRONTEND_DIST = (
    DOCKER_FRONTEND_DIST
    if DOCKER_FRONTEND_DIST.is_dir()
    else LOCAL_FRONTEND_DIST
)
FRONTEND_INDEX = FRONTEND_DIST / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("PrepPilot AI backend starting...")

    if settings.ai_mock_mode:
        logger.warning(
            "AI_MOCK_MODE=true - AI responses are static mocks."
        )
    elif settings.watsonx_configured:
        logger.info("IBM watsonx.ai credentials detected.")
    else:
        logger.warning(
            "IBM credentials not configured and AI_MOCK_MODE=false."
        )

    await init_db()
    logger.info("Database tables created / verified.")

    yield

    logger.info("PrepPilot AI backend shutting down.")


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url,
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.error(
        "Unhandled exception on %s: %s",
        request.url.path,
        exc,
        exc_info=True,
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred. Please try again.",
        },
    )


# Keep all existing backend API endpoints.
app.include_router(v1_router)


@app.get("/", include_in_schema=False)
async def serve_frontend_root():
    if not FRONTEND_INDEX.is_file():
        raise HTTPException(
            status_code=503,
            detail="Frontend build is not available.",
        )

    return FileResponse(FRONTEND_INDEX)


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_frontend_routes(full_path: str):
    if not FRONTEND_INDEX.is_file():
        raise HTTPException(
            status_code=503,
            detail="Frontend build is not available.",
        )

    requested_file = (FRONTEND_DIST / full_path).resolve()
    frontend_root = FRONTEND_DIST.resolve()

    # Prevent paths from escaping the frontend build directory.
    if not requested_file.is_relative_to(frontend_root):
        raise HTTPException(status_code=404, detail="Not found")

    # Serve existing assets and files.
    if requested_file.is_file():
        return FileResponse(requested_file)

    # Fall back to React for client-side routes.
    return FileResponse(FRONTEND_INDEX)

