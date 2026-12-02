import json
from pathlib import Path

from app.ai.citation_verifier import RawCitation, verify_citations
from app.ingestion.snapshot_store import SnapshotStore


def _setup_store(tmp_path: Path, commit_sha: str) -> SnapshotStore:
    snap_dir = tmp_path / commit_sha
    sanitized = snap_dir / "sanitized" / "src"
    sanitized.mkdir(parents=True)
    (sanitized / "app.py").write_text("line1\nline2\nline3\n", encoding="utf-8")
    meta = {
        "repo_name": "encode/starlette",
        "repo_url": "https://github.com/encode/starlette.git",
        "branch": "main",
        "commit_sha": commit_sha,
        "indexed_at": "2026-12-02T12:00:00Z",
        "file_count": 1,
        "total_bytes": 18,
        "supported_languages": ["python"],
        "ready": True,
        "files": [
            {
                "rel_path": "src/app.py",
                "language": "python",
                "parser_supported": True,
                "size_bytes": 18,
            }
        ],
    }
    (snap_dir / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    return SnapshotStore(base_dir=tmp_path, commit_sha=commit_sha)


def test_citation_verifier_filters_invalid_and_keeps_valid(tmp_path: Path) -> None:
    sha = "f" * 40
    store = _setup_store(tmp_path, sha)
    raw = [
        RawCitation(file_path="src/app.py", start_line=1, end_line=2, commit_sha=sha),
        RawCitation(file_path="src/app.py", start_line=1, end_line=99, commit_sha=sha),
        RawCitation(file_path=".env", start_line=1, end_line=1, commit_sha=sha),
        RawCitation(file_path="src/nonexistent.py", start_line=1, end_line=1, commit_sha=sha),
        RawCitation(file_path="src/app.py", start_line=1, end_line=2, commit_sha="0" * 40),
    ]
    verified = verify_citations(raw, store)
    assert len(verified) == 1
    assert verified[0].file_path == "src/app.py"
    assert verified[0].start_line == 1
    assert verified[0].end_line == 2
    assert verified[0].commit_sha == sha
    assert "line1" in verified[0].snippet
