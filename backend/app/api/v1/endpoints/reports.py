"""
Crowdsource report endpoints: submit reports, view consensus.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_any_authenticated, get_current_user
from app.crowdsource.crowdsource_service import CrowdsourceService
from app.schemas.schemas import CrowdReportCreate, CrowdReportResponse

router = APIRouter(prefix="/reports", tags=["Crowdsource Reports"])


@router.post("/", response_model=CrowdReportResponse, status_code=201)
async def submit_report(
    data: CrowdReportCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """Submit a crowdsource report (passengers and operators)."""
    svc = CrowdsourceService(db)
    try:
        report = await svc.submit_report(data, reporter_id=user["sub"])
    except ValueError as e:
        raise HTTPException(status_code=429, detail=str(e))

    return CrowdReportResponse.model_validate(report)


@router.get("/", response_model=list[CrowdReportResponse])
async def get_active_reports(
    category: str = None,
    zone: str = None,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get active crowdsource reports."""
    svc = CrowdsourceService(db)
    reports = await svc.get_active_reports(category=category, zone=zone)
    return [CrowdReportResponse.model_validate(r) for r in reports]


@router.get("/consensus")
async def get_consensus(
    category: str,
    zone: str = None,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get weighted consensus for a report category."""
    svc = CrowdsourceService(db)
    consensus = await svc.get_weighted_consensus(category=category, zone=zone)
    return consensus
