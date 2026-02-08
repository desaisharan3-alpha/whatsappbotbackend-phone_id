from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.db.init_db import init_db
from app.routers import admin, health, webhook


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.database_url:
        try:
            init_db()
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning("DB init failed (tables may already exist or DB unreachable): %s", e)
    yield


app = FastAPI(
    title="WhatsApp Automation Backend",
    description="Rule-based WhatsApp automation with webhook and enquiry storage",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(webhook.router)
app.include_router(admin.router)
