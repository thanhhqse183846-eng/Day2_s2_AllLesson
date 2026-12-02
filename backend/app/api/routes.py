from fastapi import APIRouter, HTTPException, Query, Request

from app.ai.citation_verifier import verify_citations
from app.ai.llm_client import (
    LLMProviderError,
    LLMProviderTimeoutError,
    LLMQuotaExceededError,
    RawLLMResponse,
    embed_texts_gemini,
    generate_answer_gemini,
)
from app.ai.prompt_guard import GuardedPrompt, build_guarded_prompt
from app.config import settings
from app.ingestion.secret_filter import SecurityViolationError
from app.ingestion.snapshot_store import SnapshotNotReadyError, SnapshotStore
from app.limiter import limiter
from app.parser.module_mapper import build_file_tree
from app.retrieval.hybrid_search import HybridSearcher, RetrievalResult
from app.schemas import (
    ChatRequest,
    ChatResponse,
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


def run_retrieval(store: SnapshotStore, question: str) -> RetrievalResult:
    searcher = HybridSearcher(
        snapshot_dir=store.snapshot_dir,
        embed_fn=embed_texts_gemini,
    )
    return searcher.search(question, top_k=8)


def generate_llm_answer(prompt: GuardedPrompt) -> RawLLMResponse:
    return generate_answer_gemini(prompt)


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


@router.post("/chat", response_model=ChatResponse)
@limiter.limit(lambda: f"{settings.rate_limit_per_minute}/minute")
def post_chat(request: Request, body: ChatRequest) -> ChatResponse:
    """Run hybrid retrieval -> guarded LLM -> citation verifier on fixed snapshot."""
    _ = request

    store = get_snapshot_store()
    try:
        info = store.get_snapshot_info()
    except SnapshotNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        retrieval = run_retrieval(store, body.question)
    except LLMProviderTimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except LLMQuotaExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if not retrieval.has_sufficient_evidence or not retrieval.chunks:
        return ChatResponse(
            answer=(
                "Không tìm thấy đủ bằng chứng mã nguồn liên quan trong snapshot hiện tại "
                f"({info.commit_sha[:7]}) để khẳng định câu trả lời."
            ),
            citations=[],
            commit_sha=info.commit_sha,
            abstained=True,
            retrieval_count=len(retrieval.chunks),
        )

    prompt = build_guarded_prompt(body.question, retrieval.chunks, info.commit_sha)
    try:
        raw_resp = generate_llm_answer(prompt)
    except LLMProviderTimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc
    except LLMQuotaExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    verified = verify_citations(raw_resp.citations, store)
    return ChatResponse(
        answer=raw_resp.answer,
        citations=verified,
        commit_sha=info.commit_sha,
        abstained=raw_resp.abstained,
        retrieval_count=len(retrieval.chunks),
    )
