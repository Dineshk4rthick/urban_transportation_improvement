"""
Hub state endpoint: aggregated view of all transport data.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_any_authenticated
from app.services.hub_state_service import HubStateService
from app.schemas.schemas import HubStateResponse, HubSummary

router = APIRouter(prefix="/hub", tags=["Hub State"])


@router.get("/state", response_model=HubStateResponse)
async def get_hub_state(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get the complete aggregated hub state."""
    svc = HubStateService(db)
    state = await svc.get_full_state()
    return state


@router.get("/summary", response_model=HubSummary)
async def get_hub_summary(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get just the hub summary (lightweight)."""
    svc = HubStateService(db)
    state = await svc.get_full_state()
    return state.summary
