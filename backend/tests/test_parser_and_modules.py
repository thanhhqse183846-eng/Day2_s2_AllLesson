import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.ingestion.snapshot_store import SnapshotStore
from app.main import app
from app.parser.module_mapper import build_module_graph
from app.parser.ts_parser import parse_file_chunks


def test_parse_python_and_ts_symbols_and_imports() -> None:
    py_code = (
        "from app.auth import verify_token\n\n"
        "class AuthService:\n"
        "    def login(self, user: str) -> bool:\n"
        "        return verify_token(user)\n"
    )
    py_out = parse_file_chunks(
        rel_path="app/services/auth.py",
        content=py_code,
        language="python",
        parser_supported=True,
        commit_sha="a" * 40,
    )
    assert py_out.parser_supported is True
    assert "AuthService" in py_out.symbols
    assert "login" in py_out.symbols
    assert any(imp.target == "app.auth" for imp in py_out.imports)
    assert any(c.start_line == 3 and c.end_line == 5 for c in py_out.chunks)

    ts_code = (
        "import { apiClient } from './client';\n"
        "export function fetchUsers(): void {\n"
        "  apiClient.get();\n"
        "}\n"
    )
    ts_out = parse_file_chunks(
        rel_path="src/users.ts",
        content=ts_code,
        language="typescript",
        parser_supported=True,
        commit_sha="a" * 40,
    )
    assert ts_out.parser_supported is True
    assert "fetchUsers" in ts_out.symbols
    assert any(imp.target == "./client" for imp in ts_out.imports)


def test_unsupported_language_reports_limitation_no_fake_modules() -> None:
    md_out = parse_file_chunks(
        rel_path="README.md",
        content="# Hello\nSome docs\n",
        language="markdown",
        parser_supported=False,
        commit_sha="a" * 40,
    )
    assert md_out.parser_supported is False
    assert md_out.symbols == []
    assert len(md_out.chunks) == 1

    graph = build_module_graph([md_out], commit_sha="a" * 40)
    mod = graph.modules[0]
    assert mod.parser_supported is False
    assert mod.limitation_note is not None
    assert graph.edges == []


def test_explorer_endpoints_and_forbidden_file_block(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    snap_dir = tmp_path / ("d" * 40)
    sanitized = snap_dir / "sanitized" / "src"
    sanitized.mkdir(parents=True)
    (sanitized / "main.py").write_text("def run():\n    return 1\n", encoding="utf-8")

    meta = {
        "repo_name": "encode/starlette",
        "repo_url": "https://github.com/encode/starlette.git",
        "branch": "main",
        "commit_sha": "d" * 40,
        "indexed_at": "2026-12-02T12:00:00Z",
        "file_count": 1,
        "total_bytes": 24,
        "supported_languages": ["python"],
        "ready": True,
        "files": [
            {
                "rel_path": "src/main.py",
                "language": "python",
                "parser_supported": True,
                "size_bytes": 24,
            }
        ],
        "modules": [
            {
                "id": "src/main.py",
                "name": "src.main",
                "path": "src/main.py",
                "language": "python",
                "symbols": ["run"],
                "parser_supported": True,
                "limitation_note": None,
            }
        ],
        "edges": [],
    }
    (snap_dir / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    store = SnapshotStore(base_dir=tmp_path, commit_sha="d" * 40)
    monkeypatch.setattr("app.api.routes.get_snapshot_store", lambda: store)

    client = TestClient(app)
    tree_res = client.get("/api/tree")
    assert tree_res.status_code == 200
    assert tree_res.json()[0]["name"] == "src"

    mod_res = client.get("/api/modules")
    assert mod_res.status_code == 200
    assert mod_res.json()["modules"][0]["symbols"] == ["run"]

    file_res = client.get("/api/files/content", params={"path": "src/main.py"})
    assert file_res.status_code == 200
    assert file_res.json()["total_lines"] == 2

    bad_res = client.get("/api/files/content", params={"path": ".env"})
    assert bad_res.status_code in (403, 404)
