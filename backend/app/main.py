"""FastAPI application entry point.

Registers all routers, sets up lifespan DB initialization, global error
handling, CORS, and an OpenAPI title consistent with the project docs.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.database.connection import init_db
from app.schemas.common import ErrorResponse, HealthResponse
from app.utils.errors import AppError


settings = get_settings()
logger = logging.getLogger("studyx")


# ---------------------------------------------------------------------------
# Lifespan — initialize DB on startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("StudyX backend starting up...")
    try:
        await init_db()
        logger.info("Database initialized (all tables ensured).")
    except Exception as exc:
        logger.exception("Database initialization failed: %s", exc)
        raise
    yield
    # Shutdown
    logger.info("StudyX backend shutting down.")


# ---------------------------------------------------------------------------
# App construction
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "StudyX — AI-Powered Study Partner. Step 4 adds the AI agent "
        "orchestrator with a configurable LLM provider (mock by default)."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS — origins come from FRONTEND_ORIGINS (comma-separated). Bearer-token
# auth does not rely on cookies, so credentials are only enabled for explicit
# origins (never for a wildcard).
frontend_origins = settings.frontend_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials="*" not in frontend_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    expose_headers=["Content-Disposition"],
    max_age=600,
)


# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    logger.warning("AppError on %s %s: %s (%s)", request.method, request.url.path, exc.detail, exc.error_code)
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(detail=exc.detail, error_code=exc.error_code).model_dump(),
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            detail="An internal server error occurred. Please try again.",
            error_code="INTERNAL_ERROR",
        ).model_dump(),
    )


# ---------------------------------------------------------------------------
# Root + health
# ---------------------------------------------------------------------------
@app.get("/", tags=["root"])
async def root() -> dict:
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "message": "StudyX backend is alive. See /docs for the API spec.",
    }


@app.get("/api/health", response_model=HealthResponse, tags=["root"])
async def health() -> HealthResponse:
    return HealthResponse(
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        database_url=settings.DATABASE_URL,
    )


# ---------------------------------------------------------------------------
# Router registration
# ---------------------------------------------------------------------------
from app.routers.auth import router as auth_router
from app.routers.agent_chat import router as agent_chat_router
from app.routers.documents import router as documents_router
from app.routers.harness import router as harness_router
from app.routers.memory import router as memory_router
from app.routers.resources import (
    agent_router,
    flashcards_router,
    homework_router,
    logs_router,
    notes_router,
    planner_router,
    progress_router,
    quizzes_router,
)

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(homework_router)
app.include_router(notes_router)
app.include_router(flashcards_router)
app.include_router(quizzes_router)
app.include_router(planner_router)
app.include_router(progress_router)
app.include_router(agent_router)
app.include_router(agent_chat_router)
app.include_router(memory_router)
app.include_router(harness_router)
app.include_router(logs_router)


# ---------------------------------------------------------------------------
# Logging config (best-effort)
# ---------------------------------------------------------------------------
def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO if settings.APP_ENV != "production" else logging.WARNING,
        format="%(asctime)s %(levelname)-8s [%(name)s] %(message)s",
    )


_configure_logging()
