from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db.init_db import init_db
from app.routers import admin, health, webhook, products, auth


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(webhook.router)
app.include_router(admin.router)
app.include_router(products.router)
app.include_router(auth.router)


@app.get("/")
def read_root():
    return {
        "message": "WhatsApp Automation Backend API",
        "version": "1.0.0",
        "endpoints": {
            "products": "/products",
            "categories": "/products/categories",
            "auth": "/auth",
            "docs": "/docs",
            "health": "/health"
        }
    }

# Serve static files (e.g. logo for welcome image); set WELCOME_IMAGE_URL to https://<your-app>/static/logo.png
static_dir = Path(__file__).resolve().parent.parent / "static"
if static_dir.is_dir():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
