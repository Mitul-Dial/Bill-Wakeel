"""FastAPI application entrypoint with lifecycle initialization and regulatory scheduler."""

from contextlib import asynccontextmanager
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.regulatory_agent.agent import run_scheduled_regulatory_check
from app.api import investigations, regulatory, system
from app.core.config import get_settings
from app.database.session import SessionLocal, engine
from app.models import Base
from app.regulatory.seed import seed_regulatory_knowledge_base

logger = logging.getLogger("bill_wakeel")
scheduler = BackgroundScheduler()


def _scheduled_job() -> None:
    db = SessionLocal()
    try:
        run_scheduled_regulatory_check(db)
    except Exception as exc:  # pragma: no cover
        logger.warning("Scheduled regulatory scan warning: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        seed_regulatory_knowledge_base(db)
    finally:
        db.close()

    if settings.ENABLE_REGULATORY_SCHEDULER and not scheduler.running:
        scheduler.add_job(
            _scheduled_job,
            "interval",
            minutes=max(15, settings.REGULATORY_CHECK_INTERVAL_MINUTES),
            id="regulatory_source_monitor",
            replace_existing=True,
        )
        scheduler.start()

    yield

    if scheduler.running:
        scheduler.shutdown(wait=False)


settings = get_settings()
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered Pakistani electricity bill investigation and regulatory verification platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router, prefix=settings.API_V1_PREFIX)
app.include_router(investigations.router, prefix=settings.API_V1_PREFIX)
app.include_router(regulatory.router, prefix=settings.API_V1_PREFIX)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
    }
