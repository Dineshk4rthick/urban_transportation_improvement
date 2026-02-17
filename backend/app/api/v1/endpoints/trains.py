"""
Train data ingestion and query endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_any_authenticated, require_system
from app.services.train_service import TrainService
from app.schemas.schemas import TrainUpdate, TrainResponse
from app.events.event_pipeline import event_pipeline, STREAM_TRAIN

router = APIRouter(prefix="/trains", tags=["Trains"])


@router.post("/", response_model=TrainResponse, status_code=201)
async def ingest_train_data(
    data: TrainUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_system),
):
    """Ingest train status update from external feed or simulator."""
    svc = TrainService(db)
    train = await svc.upsert_train(data)

    # Publish to event stream
    await event_pipeline.publish_event(
        STREAM_TRAIN,
        "train_update",
        {
            "train_number": data.train_number,
            "status": data.status.value,
            "delay_minutes": data.delay_minutes,
        },
    )

    return TrainResponse.model_validate(train)


@router.get("/", response_model=list[TrainResponse])
async def get_trains(
    window_hours: int = 2,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get upcoming trains within time window."""
    svc = TrainService(db)
    trains = await svc.get_upcoming_trains(window_hours=window_hours)
    return [TrainResponse.model_validate(t) for t in trains]


@router.get("/delayed", response_model=list[TrainResponse])
async def get_delayed_trains(
    min_delay: int = 3,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get currently delayed trains."""
    svc = TrainService(db)
    trains = await svc.get_delayed_trains(min_delay_minutes=min_delay)
    return [TrainResponse.model_validate(t) for t in trains]


@router.get("/{train_id}", response_model=TrainResponse)
async def get_train(
    train_id: str,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get a specific train by ID."""
    svc = TrainService(db)
    train = await svc.get_train_by_id(train_id)
    if not train:
        raise HTTPException(status_code=404, detail="Train not found")
    return TrainResponse.model_validate(train)
