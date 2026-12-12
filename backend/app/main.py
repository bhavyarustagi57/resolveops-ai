import logging
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agent.manager import InvestigationTaskManager
from app.agent.provider import GeminiModelProvider
from app.agent.runtime import RunLimits
from app.api.routes import router
from app.config import get_settings
from app.db import SessionFactory
from app.errors import AppError
from app.observability import configure_structured_logging, request_id_context
from app.tools.database import create_readonly_tool_session_factory

logger = logging.getLogger("resolveops.api")
settings = get_settings()
configure_structured_logging()


def _provider_factory() -> GeminiModelProvider:
    if settings.gemini_api_key is None or not settings.llm_model.strip():
        raise RuntimeError("Gemini provider configuration is incomplete")
    return GeminiModelProvider(
        settings.gemini_api_key.get_secret_value(),
        settings.llm_model.strip(),
        max_output_tokens=settings.model_max_output_tokens,
    )


@asynccontextmanager
async def lifespan(application: FastAPI):
    readonly_url = settings.mcp_readonly_database_url or ""
    readonly_factory = create_readonly_tool_session_factory(
        readonly_url, expected_role=settings.mcp_database_role
    )
    readonly_factory.kw["bind"].dispose()
    manager = InvestigationTaskManager(
        SessionFactory,
        _provider_factory,
        readonly_url,
        RunLimits(
            max_model_calls=settings.run_max_model_calls,
            max_tool_calls=settings.run_max_tool_calls,
            max_reported_tokens=settings.run_max_reported_tokens,
            timeout_seconds=settings.run_timeout_seconds,
        ),
        readonly_database_role=settings.mcp_database_role,
    )
    application.state.investigation_manager = manager
    manager.recover_interrupted()
    yield
    await manager.shutdown()


app = FastAPI(
    title="ResolveOps AI API",
    version="0.1.0",
    description="Session-isolated synthetic procurement investigation API.",
    lifespan=lifespan,
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url=None,
    max_body_size=settings.max_request_body_bytes,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=[
        "Content-Type",
        "Idempotency-Key",
        "X-ResolveOps-CSRF",
        "Last-Event-ID",
        "X-Request-ID",
    ],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID", "")
    request_id = supplied if re.fullmatch(r"[A-Za-z0-9._-]{1,64}", supplied) else str(uuid4())
    token = request_id_context.set(request_id)
    started = time.monotonic()
    try:
        response = await call_next(request)
    finally:
        request_id_context.reset(token)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path == "/docs" and settings.docs_enabled:
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src https://cdn.jsdelivr.net 'unsafe-inline'; "
            "style-src https://cdn.jsdelivr.net 'unsafe-inline'; img-src data:; "
            "frame-ancestors 'none'"
        )
    elif request.url.path.startswith(("/api/", "/health", "/ready", "/openapi.json")):
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    else:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.cookie_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    logger.info(
        "request.complete",
        extra={
            "request_id": request_id,
            "http_method": request.method,
            "http_path": request.url.path,
            "http_status": response.status_code,
            "duration_ms": round((time.monotonic() - started) * 1000),
        },
    )
    return response


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {"location": [str(item) for item in error["loc"]], "message": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "details": details,
            }
        },
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, _exc: Exception) -> JSONResponse:
    logger.error("Unhandled API error", extra={"path": request.url.path})
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "Unexpected server error"}},
    )


app.include_router(router)

frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
