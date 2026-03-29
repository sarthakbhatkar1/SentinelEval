from __future__ import annotations

from fastapi import APIRouter

from backend.core.router import get_router
from backend.schemas.api import APIResponse, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/api/v1/health", response_model=APIResponse[HealthResponse])
async def health_check():
    provider_router = get_router()
    providers = provider_router.list_providers()
    configured = sum(1 for p in providers if p["available"])

    return APIResponse(
        data=HealthResponse(
            status="ok",
            version="0.1.0",
            providers_configured=configured,
        )
    )
