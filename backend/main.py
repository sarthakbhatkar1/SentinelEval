from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.middleware.logging import RequestLoggingMiddleware
from backend.api.routes import dashboard, guardrails, health, logs, providers, redteam, runs
from backend.config.settings import get_settings
from backend.core.runner import reset_orphaned_runs
from backend.models.database import init_db

logging.basicConfig(
    level=get_settings().log_level.upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # If we got killed mid-run last time, those rows are stuck in
    # `pending`/`running` forever. Mark them failed so the UI moves on.
    await reset_orphaned_runs()
    yield


app = FastAPI(
    title="SentinelEval",
    description="Production-grade LLM evaluation and red-teaming framework",
    version="0.1.0",
    lifespan=lifespan,
)

settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)

app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(runs.router)
app.include_router(redteam.router)
app.include_router(guardrails.router)
app.include_router(providers.router)
app.include_router(logs.router)
