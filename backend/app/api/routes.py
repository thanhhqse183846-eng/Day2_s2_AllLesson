from fastapi import APIRouter

from app.schemas import HealthResponse

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return service health and current snapshot readiness."""
    return HealthResponse(status="ok", commit_sha=None, ready=False)
