from fastapi import APIRouter, HTTPException

from app.config import settings
from app.ingestion.snapshot_store import SnapshotNotReadyError, SnapshotStore
from app.schemas import HealthResponse, SnapshotInfo

router = APIRouter(prefix="/api")


def get_snapshot_store() -> SnapshotStore:
    return SnapshotStore(
        base_dir=settings.snapshot_base_dir,
        commit_sha=settings.sample_commit_sha,
    )


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return service health and current snapshot readiness."""
    store = get_snapshot_store()
    ready = store.is_ready()
    return HealthResponse(
        status="ok",
        commit_sha=settings.sample_commit_sha if ready else None,
        ready=ready,
    )


@router.get("/snapshot", response_model=SnapshotInfo)
def get_snapshot() -> SnapshotInfo:
    """Return fixed snapshot metadata and version constraints."""
    store = get_snapshot_store()
    try:
        return store.get_snapshot_info()
    except SnapshotNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
