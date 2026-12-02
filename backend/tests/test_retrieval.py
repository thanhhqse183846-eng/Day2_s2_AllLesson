from pathlib import Path
import numpy as np

from app.parser.ts_parser import CodeChunk
from app.retrieval.hybrid_search import HybridSearcher
from app.retrieval.index_builder import IndexBuilder


def _fake_embed(texts: list[str]) -> np.ndarray:
    vecs: list[list[float]] = []
    for t in texts:
        low = t.lower()
        v = [
            1.0 if "verify_token" in low or "auth" in low or "login" in low else 0.0,
            1.0 if "route" in low or "endpoint" in low else 0.0,
            1.0 if "database" in low or "sql" in low else 0.0,
            0.1,
        ]
        vecs.append(v)
    return np.array(vecs, dtype=np.float32)


def test_hybrid_search_finds_exact_symbol_and_semantic_match(tmp_path: Path) -> None:
    chunks = [
        CodeChunk(
            chunk_id="app/auth.py:1-5",
            file_path="app/auth.py",
            language="python",
            symbol="verify_token",
            start_line=1,
            end_line=5,
            commit_sha="a" * 40,
            content="def verify_token(token: str) -> bool:\n    return token.startswith('ok')\n",
        ),
        CodeChunk(
            chunk_id="app/db.py:1-4",
            file_path="app/db.py",
            language="python",
            symbol="connect_db",
            start_line=1,
            end_line=4,
            commit_sha="a" * 40,
            content="def connect_db() -> str:\n    return 'sqlite:///app.db'\n",
        ),
    ]
    IndexBuilder(embed_fn=_fake_embed).build(chunks, tmp_path)

    searcher = HybridSearcher(snapshot_dir=tmp_path, embed_fn=_fake_embed)
    res = searcher.search("Hàm verify_token hoạt động thế nào?", top_k=2)
    assert res.has_sufficient_evidence is True
    assert len(res.chunks) >= 1
    assert res.chunks[0].file_path == "app/auth.py"
    assert res.chunks[0].start_line == 1
    assert res.chunks[0].commit_sha == "a" * 40


def test_irrelevant_query_marks_insufficient_evidence(tmp_path: Path) -> None:
    chunks = [
        CodeChunk(
            chunk_id="app/auth.py:1-5",
            file_path="app/auth.py",
            language="python",
            symbol="verify_token",
            start_line=1,
            end_line=5,
            commit_sha="a" * 40,
            content="def verify_token(token: str) -> bool:\n    return True\n",
        )
    ]

    def orthogonal_embed(texts: list[str]) -> np.ndarray:
        out = []
        for t in texts:
            if "quantum" in t.lower() or "blockchain" in t.lower():
                out.append([0.0, 0.0, 0.0, 1.0])
            else:
                out.append([1.0, 0.0, 0.0, 0.0])
        return np.array(out, dtype=np.float32)

    IndexBuilder(embed_fn=orthogonal_embed).build(chunks, tmp_path)
    searcher = HybridSearcher(snapshot_dir=tmp_path, embed_fn=orthogonal_embed)
    res = searcher.search("quantum blockchain smart contract ở đâu?", top_k=3)
    assert res.has_sufficient_evidence is False
