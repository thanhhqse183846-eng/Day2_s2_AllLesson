from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse


class RepoIngestionError(Exception):
    """Raised when repository URL, permissions, or commit checkout fails."""


@dataclass(frozen=True)
class LoadedRepo:
    repo_name: str
    repo_url: str
    branch: str
    commit_sha: str
    workspace_dir: Path
    loaded_at: str


_COMMIT_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def _validate_repo_url(repo_url: str) -> str:
    parsed = urlparse(repo_url.strip())
    if parsed.scheme != "https" or parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        raise RepoIngestionError(
            "Invalid repository URL: only public https://github.com/... URLs are allowed."
        )
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise RepoIngestionError("Invalid GitHub repository URL path.")
    owner = parts[0]
    repo = parts[1].removesuffix(".git")
    return f"{owner}/{repo}"


def _run_git(args: list[str], cwd: Path | None = None) -> str:
    cmd = ["git", "-c", "core.hooksPath=/dev/null", *args]
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if proc.returncode != 0:
        raise RepoIngestionError(f"Git command failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def load_fixed_snapshot(
    repo_url: str,
    branch: str,
    commit_sha: str,
    target_dir: Path,
) -> LoadedRepo:
    """Clone or reuse public GitHub repo at the exact fixed commit_sha without executing hooks."""
    repo_name = _validate_repo_url(repo_url)
    if not _COMMIT_RE.match(commit_sha):
        raise RepoIngestionError("Invalid commit SHA format.")

    snapshot_root = target_dir / commit_sha
    repo_dir = snapshot_root / "repo"

    if not repo_dir.exists():
        snapshot_root.mkdir(parents=True, exist_ok=True)
        _run_git(["clone", "--no-checkout", "--branch", branch, repo_url, str(repo_dir)])
        _run_git(["checkout", commit_sha], cwd=repo_dir)

    actual_sha = _run_git(["rev-parse", "HEAD"], cwd=repo_dir)
    if not actual_sha.lower().startswith(commit_sha.lower()):
        raise RepoIngestionError(
            f"Checked-out commit {actual_sha} does not match expected commit {commit_sha}."
        )

    return LoadedRepo(
        repo_name=repo_name,
        repo_url=repo_url,
        branch=branch,
        commit_sha=actual_sha,
        workspace_dir=repo_dir,
        loaded_at=datetime.now(timezone.utc).isoformat(),
    )
