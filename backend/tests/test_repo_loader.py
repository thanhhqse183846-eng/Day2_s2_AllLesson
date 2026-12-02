import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.ingestion.repo_loader import RepoIngestionError, load_fixed_snapshot
from app.ingestion.snapshot_store import SnapshotStore
from app.main import app


def test_invalid_repo_url_raises_error(tmp_path: Path) -> None:
    with pytest.raises(RepoIngestionError, match="URL"):
        load_fixed_snapshot(
            repo_url="file:///etc/passwd",
            branch="main",
            commit_sha="a" * 40,
            target_dir=tmp_path,
        )


def test_commit_mismatch_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run_git(args: list[str], cwd: Path | None = None) -> str:
        if "rev-parse" in args:
            return "b" * 40
        return ""

    monkeypatch.setattr("app.ingestion.repo_loader._run_git", fake_run_git)
    with pytest.raises(RepoIngestionError, match="commit"):
        load_fixed_snapshot(
            repo_url="https://github.com/encode/starlette.git",
            branch="main",
            commit_sha="a" * 40,
            target_dir=tmp_path,
        )


def test_snapshot_endpoint_returns_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    snap_dir = tmp_path / ("c" * 40)
    snap_dir.mkdir(parents=True)
    meta = {
        "repo_name": "encode/starlette",
        "repo_url": "https://github.com/encode/starlette.git",
        "branch": "main",
        "commit_sha": "c" * 40,
        "indexed_at": "2026-12-02T12:00:00Z",
        "file_count": 42,
        "total_bytes": 12345,
        "supported_languages": ["python"],
        "ready": True,
        "files": [],
    }
    (snap_dir / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    store = SnapshotStore(base_dir=tmp_path, commit_sha="c" * 40)
    monkeypatch.setattr("app.api.routes.get_snapshot_store", lambda: store)

    client = TestClient(app)
    res = client.get("/api/snapshot")
    assert res.status_code == 200
    body = res.json()
    assert body["repo_name"] == "encode/starlette"
    assert body["commit_sha"] == "c" * 40
    assert body["ready"] is True
