from __future__ import annotations

import logging

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config.settings import get_settings
from backend.models.database import init_db
from backend.api.middleware.logging import RequestLoggingMiddleware
from backend.api.routes import runs, redteam, guardrails, providers, logs, health, dashboard

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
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
