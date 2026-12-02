from dataclasses import dataclass
from datetime import datetime, timezone
import io
from pathlib import Path
import re
import subprocess
import tarfile
from urllib.parse import urlparse
import httpx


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


def _download_github_tarball(repo_name: str, commit_sha: str, repo_dir: Path) -> str:
    """Fetch exact commit tarball via GitHub REST API and extract safely without symlinks."""
    url = f"https://api.github.com/repos/{repo_name}/tarball/{commit_sha}"
    try:
        with httpx.Client(follow_redirects=True, timeout=120.0) as client:
            resp = client.get(url, headers={"Accept": "application/vnd.github+json"})
            if resp.status_code != 200:
                raise RepoIngestionError(
                    f"Failed to download repository archive (HTTP {resp.status_code})."
                )
            data = resp.content
    except httpx.HTTPError as exc:
        raise RepoIngestionError(f"Network error downloading repository archive: {exc}") from exc

    repo_dir.mkdir(parents=True, exist_ok=True)
    root_resolved = repo_dir.resolve()
    extracted_sha = commit_sha

    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk():
                continue
            parts = Path(member.name).parts
            if len(parts) <= 1:
                if parts and "-" in parts[0]:
                    extracted_sha = parts[0].rsplit("-", 1)[-1]
                continue
            rel = Path(*parts[1:])
            if ".." in rel.parts or rel.is_absolute():
                continue
            dest = (repo_dir / rel).resolve()
            if not dest.is_relative_to(root_resolved):
                continue
            if member.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                dest.parent.mkdir(parents=True, exist_ok=True)
                fobj = tf.extractfile(member)
                if fobj is not None:
                    dest.write_bytes(fobj.read())

    return extracted_sha


def load_fixed_snapshot(
    repo_url: str,
    branch: str,
    commit_sha: str,
    target_dir: Path,
) -> LoadedRepo:
    """Clone or download public GitHub repo at the exact fixed commit_sha without executing hooks."""
    repo_name = _validate_repo_url(repo_url)
    if not _COMMIT_RE.match(commit_sha):
        raise RepoIngestionError("Invalid commit SHA format.")

    snapshot_root = target_dir / commit_sha
    repo_dir = snapshot_root / "repo"

    actual_sha = commit_sha
    if not repo_dir.exists():
        snapshot_root.mkdir(parents=True, exist_ok=True)
        try:
            _run_git(["clone", "--no-checkout", "--branch", branch, repo_url, str(repo_dir)])
            _run_git(["checkout", commit_sha], cwd=repo_dir)
            actual_sha = _run_git(["rev-parse", "HEAD"], cwd=repo_dir)
        except RepoIngestionError as git_err:
            if "commit" in str(git_err).lower():
                raise
            if repo_dir.exists():
                import shutil
                shutil.rmtree(repo_dir, ignore_errors=True)
            actual_sha = _download_github_tarball(repo_name, commit_sha, repo_dir)
    else:
        if (repo_dir / ".git").exists():
            actual_sha = _run_git(["rev-parse", "HEAD"], cwd=repo_dir)

    if not (
        actual_sha.lower().startswith(commit_sha.lower())
        or commit_sha.lower().startswith(actual_sha.lower())
    ):
        raise RepoIngestionError(
            f"Checked-out commit {actual_sha} does not match expected commit {commit_sha}."
        )
    resolved_sha = commit_sha if len(commit_sha) >= len(actual_sha) else actual_sha

    return LoadedRepo(
        repo_name=repo_name,
        repo_url=repo_url,
        branch=branch,
        commit_sha=resolved_sha,
        workspace_dir=repo_dir,
        loaded_at=datetime.now(timezone.utc).isoformat(),
    )
