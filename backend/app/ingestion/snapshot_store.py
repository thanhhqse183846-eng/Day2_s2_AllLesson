import json
from pathlib import Path
from typing import Any

from app.ingestion.secret_filter import resolve_safe_path
from app.schemas import SnapshotInfo


class SnapshotNotReadyError(Exception):
    """Raised when snapshot metadata or files are not yet indexed."""


class SnapshotStore:
    """Manages persisted snapshot metadata and safe file access for a single commit SHA."""

    def __init__(self, base_dir: Path, commit_sha: str) -> None:
        self.base_dir = base_dir
        self.commit_sha = commit_sha

    @property
    def snapshot_dir(self) -> Path:
        return self.base_dir / self.commit_sha

    @property
    def repo_dir(self) -> Path:
        return self.snapshot_dir / "repo"

    @property
    def sanitized_dir(self) -> Path:
        return self.snapshot_dir / "sanitized"

    @property
    def metadata_path(self) -> Path:
        return self.snapshot_dir / "metadata.json"

    def is_ready(self) -> bool:
        return self.metadata_path.exists()

    def save_metadata(self, payload: dict[str, Any]) -> None:
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def load_raw_metadata(self) -> dict[str, Any]:
        if not self.metadata_path.exists():
            raise SnapshotNotReadyError("Snapshot chưa được khởi tạo hoặc chưa sẵn sàng.")
        data: dict[str, Any] = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        return data

    def get_snapshot_info(self) -> SnapshotInfo:
        data = self.load_raw_metadata()
        return SnapshotInfo(
            repo_name=str(data["repo_name"]),
            repo_url=str(data["repo_url"]),
            branch=str(data["branch"]),
            commit_sha=str(data["commit_sha"]),
            indexed_at=str(data["indexed_at"]),
            file_count=int(data["file_count"]),
            total_bytes=int(data["total_bytes"]),
            supported_languages=list(data.get("supported_languages", [])),
            ready=bool(data.get("ready", True)),
        )

    def get_allowed_files_map(self) -> dict[str, dict[str, Any]]:
        data = self.load_raw_metadata()
        files: list[dict[str, Any]] = list(data.get("files", []))
        return {str(f["rel_path"]): f for f in files}

    def read_allowed_file_lines(self, rel_path: str) -> tuple[list[str], dict[str, Any]]:
        allowed = self.get_allowed_files_map()
        normalized = rel_path.replace("\\", "/").lstrip("./")
        if normalized not in allowed:
            raise PermissionError(f"File không hợp lệ hoặc đã bị lọc: {rel_path}")
        safe_path = resolve_safe_path(self.sanitized_dir, normalized)
        content = safe_path.read_text(encoding="utf-8")
        return content.splitlines(), allowed[normalized]
