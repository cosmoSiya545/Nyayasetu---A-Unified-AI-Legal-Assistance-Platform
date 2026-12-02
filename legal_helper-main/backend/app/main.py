"""FastAPI application entry point."""
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, engine
from app.routes import (
    admin,
    auth,
    bookmarks,
    conversations,
    documents,
    feedback,
    health,
    legal_information,
    portals,
)

# Import models so create_all sees every table.
import app.models  # noqa: F401

logger = logging.getLogger("legal-platform")

app = FastAPI(
    title="Legal Information Platform API",
    description="Backend for a legal-information platform (tenant, consumer, harassment, RTI).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _ensure_message_domain_column():
    """Add messages.domain to databases created before this column existed (SQLite or Postgres)."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "messages" not in inspector.get_table_names():
        return
    if "domain" in {c["name"] for c in inspector.get_columns("messages")}:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE messages ADD COLUMN domain VARCHAR(50)"))
    logger.info("Added messages.domain column.")


@app.on_event("startup")
def on_startup():
    # Create tables automatically for easy local setup.
    # (Alembic migrations are also available for production use.)
    Base.metadata.create_all(bind=engine)
    _ensure_message_domain_column()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
    message = first.get("msg", "Invalid input.")
    detail = f"{field}: {message}" if field else message
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content={"detail": detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Never leak stack traces to clients.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Something went wrong on our side. Please try again."},
    )


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(conversations.router)
app.include_router(legal_information.router)
app.include_router(documents.router)
app.include_router(portals.router)
app.include_router(feedback.router)
app.include_router(bookmarks.router)
app.include_router(admin.router)


@app.get("/", tags=["health"])
def root():
    return {"name": "Legal Information Platform API", "docs": "/docs", "health": "/health"}
