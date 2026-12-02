from dataclasses import dataclass
from pathlib import Path
import re
from urllib.parse import unquote


class SecurityViolationError(Exception):
    """Raised when a path, symlink, secret, or size limit violates ingestion policy."""


FORBIDDEN_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
    ".next",
    ".cache",
}

FORBIDDEN_FILENAMES = {
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    ".env.test",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    ".npmrc",
    ".pypirc",
    "credentials.json",
    "service-account.json",
}

FORBIDDEN_EXTENSIONS = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
    ".sqlite",
    ".db",
    ".pyc",
    ".pyo",
    ".so",
    ".dll",
    ".exe",
    ".bin",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".whl",
}

SECRET_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"sk-(?:proj-|live-|test-)?[0-9A-Za-z\-_]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"github_pat_[0-9A-Za-z_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    re.compile(r"(?i)(?:api_key|secret_key|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-\.]{16,}['\"]"),
]

LANGUAGE_BY_EXT: dict[str, tuple[str, bool]] = {
    ".py": ("python", True),
    ".js": ("javascript", True),
    ".jsx": ("javascript", True),
    ".ts": ("typescript", True),
    ".tsx": ("typescript", True),
    ".md": ("markdown", False),
    ".json": ("json", False),
    ".yaml": ("yaml", False),
    ".yml": ("yaml", False),
    ".toml": ("toml", False),
    ".txt": ("text", False),
    ".html": ("html", False),
    ".css": ("css", False),
    ".sh": ("shell", False),
}


@dataclass(frozen=True)
class ValidatedFile:
    rel_path: str
    language: str
    parser_supported: bool
    size_bytes: int
    sanitized_content: str
    secrets_redacted_count: int


@dataclass(frozen=True)
class FilterResult:
    valid_files: list[ValidatedFile]
    excluded_paths: list[str]
    total_bytes: int


def resolve_safe_path(workspace_root: Path, rel_path: str) -> Path:
    """Resolve rel_path strictly inside workspace_root; block traversal & outside symlinks."""
    decoded = unquote(rel_path).replace("\\", "/").strip()
    if not decoded or decoded.startswith("/") or ".." in Path(decoded).parts:
        raise SecurityViolationError(f"Invalid or traversal path rejected: {rel_path}")

    root_resolved = workspace_root.resolve()
    candidate = workspace_root / decoded
    if candidate.is_symlink():
        target = candidate.resolve()
        if not target.is_relative_to(root_resolved):
            raise SecurityViolationError(f"Symlink escapes workspace: {rel_path}")

    resolved = candidate.resolve()
    if not resolved.is_relative_to(root_resolved):
        raise SecurityViolationError(f"Path escapes workspace: {rel_path}")
    return resolved


def _is_forbidden_path(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    if any(part in FORBIDDEN_DIRS for part in parts):
        return True
    name = Path(rel_path).name.lower()
    if name in FORBIDDEN_FILENAMES or name.startswith(".env."):
        return True
    ext = Path(rel_path).suffix.lower()
    return ext in FORBIDDEN_EXTENSIONS


def sanitize_secrets(content: str) -> tuple[str, int]:
    """Redact potential secret patterns inside allowed code/text files."""
    count = 0
    sanitized = content
    for pattern in SECRET_PATTERNS:
        sanitized, hits = pattern.subn("[REDACTED_SECRET]", sanitized)
        count += hits
    return sanitized, count


def detect_language(rel_path: str) -> tuple[str, bool]:
    ext = Path(rel_path).suffix.lower()
    return LANGUAGE_BY_EXT.get(ext, ("text", False))


def filter_repository_files(
    root: Path,
    max_files: int = 500,
    max_bytes: int = 20_971_520,
) -> FilterResult:
    """Walk root safely, exclude forbidden files/dirs, redact inline secrets, enforce limits."""
    root_resolved = root.resolve()
    valid_files: list[ValidatedFile] = []
    excluded_paths: list[str] = []
    total_bytes = 0

    for item in sorted(root_resolved.rglob("*")):
        if item.is_dir():
            continue
        rel = item.relative_to(root_resolved).as_posix()

        if item.is_symlink():
            target = item.resolve()
            if not target.is_relative_to(root_resolved):
                excluded_paths.append(rel)
                continue

        if _is_forbidden_path(rel):
            excluded_paths.append(rel)
            continue

        try:
            raw_bytes = item.read_bytes()
        except OSError:
            excluded_paths.append(rel)
            continue

        if b"\x00" in raw_bytes[:4096]:
            excluded_paths.append(rel)
            continue

        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            excluded_paths.append(rel)
            continue

        if len(valid_files) >= max_files:
            raise SecurityViolationError(
                f"Repository exceeds max_files limit ({max_files})."
            )
        if total_bytes + len(raw_bytes) > max_bytes:
            raise SecurityViolationError(
                f"Repository exceeds max_total_bytes limit ({max_bytes})."
            )

        sanitized, redacted = sanitize_secrets(text)
        language, parser_supported = detect_language(rel)
        valid_files.append(
            ValidatedFile(
                rel_path=rel,
                language=language,
                parser_supported=parser_supported,
                size_bytes=len(raw_bytes),
                sanitized_content=sanitized,
                secrets_redacted_count=redacted,
            )
        )
        total_bytes += len(raw_bytes)

    return FilterResult(
        valid_files=valid_files,
        excluded_paths=excluded_paths,
        total_bytes=total_bytes,
    )
