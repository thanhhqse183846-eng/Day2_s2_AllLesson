from fastapi import APIRouter, HTTPException, Query

from app.config import settings
from app.ingestion.secret_filter import SecurityViolationError
from app.ingestion.snapshot_store import SnapshotNotReadyError, SnapshotStore
from app.parser.module_mapper import build_file_tree
from app.schemas import (
    FileContentResponse,
    HealthResponse,
    ModuleEdge,
    ModuleGraph,
    ModuleNode,
    SnapshotInfo,
    TreeNode,
)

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


@router.get("/tree", response_model=list[TreeNode])
def get_tree() -> list[TreeNode]:
    """Return validated file tree for the active snapshot."""
    store = get_snapshot_store()
    try:
        data = store.load_raw_metadata()
    except SnapshotNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return build_file_tree(list(data.get("files", [])))


@router.get("/modules", response_model=ModuleGraph)
def get_modules() -> ModuleGraph:
    """Return parsed modules and evidence-backed import relations."""
    store = get_snapshot_store()
    try:
        data = store.load_raw_metadata()
    except SnapshotNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    modules = [ModuleNode.model_validate(m) for m in data.get("modules", [])]
    edges = [ModuleEdge.model_validate(e) for e in data.get("edges", [])]
    return ModuleGraph(
        commit_sha=str(data["commit_sha"]),
        modules=modules,
        edges=edges,
    )


@router.get("/files/content", response_model=FileContentResponse)
def get_file_content(path: str = Query(..., min_length=1)) -> FileContentResponse:
    """Return sanitized file lines for a validated snapshot path."""
    store = get_snapshot_store()
    try:
        info = store.get_snapshot_info()
        lines, meta = store.read_allowed_file_lines(path)
    except SnapshotNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (PermissionError, SecurityViolationError) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return FileContentResponse(
        path=str(meta["rel_path"]),
        commit_sha=info.commit_sha,
        language=str(meta.get("language", "text")),
        parser_supported=bool(meta.get("parser_supported", False)),
        total_lines=len(lines),
        lines=lines,
    )
