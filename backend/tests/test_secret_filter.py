from pathlib import Path
import os
import pytest

from app.ingestion.secret_filter import (
    SecurityViolationError,
    filter_repository_files,
    resolve_safe_path,
)


def test_excludes_forbidden_files_and_dirs(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("SECRET=123", encoding="utf-8")
    (tmp_path / "id_rsa").write_text("PRIVATE KEY", encoding="utf-8")
    nm = tmp_path / "node_modules" / "pkg"
    nm.mkdir(parents=True)
    (nm / "index.js").write_text("console.log(1);", encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "app.py").write_text("def hello():\n    return 'world'\n", encoding="utf-8")

    result = filter_repository_files(tmp_path)
    rel_paths = [f.rel_path for f in result.valid_files]
    assert rel_paths == ["src/app.py"]
    assert ".env" in result.excluded_paths
    assert "id_rsa" in result.excluded_paths
    assert any("node_modules" in p for p in result.excluded_paths)


def test_masks_inline_secrets_in_code_files(tmp_path: Path) -> None:
    (tmp_path / "config.py").write_text(
        'API_KEY = "AIzaSyFakeKey1234567890abcdefghij"\n'
        'OPENAI = "sk-proj-1234567890abcdefghijklmnop"\n'
        'NAME = "spec20"\n',
        encoding="utf-8",
    )
    result = filter_repository_files(tmp_path)
    assert len(result.valid_files) == 1
    vf = result.valid_files[0]
    assert "AIzaSyFakeKey" not in vf.sanitized_content
    assert "sk-proj-123456" not in vf.sanitized_content
    assert "[REDACTED_SECRET]" in vf.sanitized_content
    assert vf.secrets_redacted_count >= 2


def test_blocks_path_traversal(tmp_path: Path) -> None:
    ws = tmp_path / "workspace"
    ws.mkdir()
    (tmp_path / "outside.txt").write_text("top-secret", encoding="utf-8")
    (ws / "good.py").write_text("x = 1", encoding="utf-8")

    with pytest.raises(SecurityViolationError):
        resolve_safe_path(ws, "../outside.txt")

    with pytest.raises(SecurityViolationError):
        resolve_safe_path(ws, "%2e%2e/outside.txt")


def test_blocks_outside_symlink(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ws = tmp_path / "workspace"
    ws.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("top-secret", encoding="utf-8")
    link_path = ws / "bad_link.py"
    link_path.write_text("placeholder", encoding="utf-8")

    orig_is_symlink = Path.is_symlink
    orig_resolve = Path.resolve

    def fake_is_symlink(self: Path) -> bool:
        if self == link_path:
            return True
        return orig_is_symlink(self)

    def fake_resolve(self: Path, strict: bool = False) -> Path:
        if self == link_path:
            return outside.resolve()
        return orig_resolve(self, strict=strict)

    monkeypatch.setattr(Path, "is_symlink", fake_is_symlink)
    monkeypatch.setattr(Path, "resolve", fake_resolve)

    with pytest.raises(SecurityViolationError, match="Symlink"):
        resolve_safe_path(ws, "bad_link.py")


def test_rejects_exceeding_max_files(tmp_path: Path) -> None:
    for i in range(6):
        (tmp_path / f"f{i}.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(SecurityViolationError, match="max_files"):
        filter_repository_files(tmp_path, max_files=5)
