from pydantic import BaseModel

from app.ingestion.secret_filter import SecurityViolationError
from app.ingestion.snapshot_store import SnapshotStore
from app.schemas import VerifiedCitation


class RawCitation(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    commit_sha: str


def verify_citations(
    raw_citations: list[RawCitation],
    store: SnapshotStore,
) -> list[VerifiedCitation]:
    """Validate every citation against the fixed commit snapshot; drop any invalid/fake entry."""
    expected_sha = store.get_snapshot_info().commit_sha
    verified: list[VerifiedCitation] = []
    seen: set[tuple[str, int, int]] = set()

    for item in raw_citations:
        if item.commit_sha.lower() != expected_sha.lower():
            continue
        if item.start_line < 1 or item.end_line < item.start_line:
            continue
        try:
            lines, meta = store.read_allowed_file_lines(item.file_path)
        except (PermissionError, SecurityViolationError, FileNotFoundError):
            continue

        total_lines = len(lines)
        if item.end_line > total_lines:
            continue

        norm_path = str(meta["rel_path"])
        key = (norm_path, item.start_line, item.end_line)
        if key in seen:
            continue
        seen.add(key)

        snippet = "\n".join(lines[item.start_line - 1 : item.end_line])
        verified.append(
            VerifiedCitation(
                file_path=norm_path,
                start_line=item.start_line,
                end_line=item.end_line,
                commit_sha=expected_sha,
                snippet=snippet[:600],
            )
        )

    return verified
