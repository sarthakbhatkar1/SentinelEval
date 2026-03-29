from __future__ import annotations

from fastapi import APIRouter

from backend.core.router import get_router
from backend.schemas.api import APIResponse, ProviderInfo

router = APIRouter(prefix="/api/v1/providers", tags=["providers"])


@router.get("", response_model=APIResponse[list[ProviderInfo]])
async def list_providers():
    provider_router = get_router()
    providers = provider_router.list_providers()
    return APIResponse(
        data=[ProviderInfo(**p) for p in providers]
    )
