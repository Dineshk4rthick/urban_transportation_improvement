"""
Synchronization actions endpoints: view, approve, reject actions.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_operator, require_any_authenticated
from app.services.action_service import ActionService
from app.schemas.schemas import ActionResponse, ActionApproval
from app.events.event_pipeline import event_pipeline

router = APIRouter(prefix="/actions", tags=["Actions"])


@router.get("/", response_model=list[ActionResponse])
async def get_active_actions(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get all active synchronization actions."""
    svc = ActionService(db)
    actions = await svc.get_active_actions()
    return [ActionResponse.model_validate(a) for a in actions]


@router.get("/pending", response_model=list[ActionResponse])
async def get_pending_approvals(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_operator),
):
    """Get actions awaiting operator approval."""
    svc = ActionService(db)
    actions = await svc.get_pending_approvals()
    return [ActionResponse.model_validate(a) for a in actions]


@router.post("/{action_id}/approve", response_model=ActionResponse)
async def approve_action(
    action_id: str,
    approval: ActionApproval,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    """Approve or reject a proposed action."""
    svc = ActionService(db)
    try:
        action = await svc.approve_action(action_id, approval, user["sub"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await event_pipeline.broadcast_action({
        "action_id": action_id,
        "status": action.status.value,
        "approved_by": user["username"],
    })

    return ActionResponse.model_validate(action)


@router.get("/history", response_model=list[ActionResponse])
async def get_action_history(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_operator),
):
    """Get action history."""
    svc = ActionService(db)
    actions = await svc.get_action_history(limit=limit)
    return [ActionResponse.model_validate(a) for a in actions]
