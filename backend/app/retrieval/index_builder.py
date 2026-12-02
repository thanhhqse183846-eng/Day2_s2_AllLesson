from collections.abc import Callable
import json
from pathlib import Path
import sqlite3
import time
import numpy as np
from numpy.typing import NDArray

from app.parser.ts_parser import CodeChunk

EmbedFn = Callable[[list[str]], NDArray[np.float32]]


class IndexBuilder:
    """Builds SQLite FTS5 keyword index and local NumPy vector index for a snapshot."""

    def __init__(self, embed_fn: EmbedFn) -> None:
        self.embed_fn = embed_fn

    def build(self, chunks: list[CodeChunk], snapshot_dir: Path) -> None:
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        db_path = snapshot_dir / "fts.db"
        if db_path.exists():
            db_path.unlink()

        conn = sqlite3.connect(str(db_path))
        try:
            conn.execute(
                """
                CREATE TABLE chunks (
                    idx INTEGER PRIMARY KEY,
                    chunk_id TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    language TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    commit_sha TEXT NOT NULL,
                    content TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE chunks_fts USING fts5(
                    file_path,
                    symbol,
                    content,
                    content='chunks',
                    content_rowid='idx'
                )
                """
            )
            for idx, ch in enumerate(chunks):
                sym = ch.symbol or ""
                conn.execute(
                    """
                    INSERT INTO chunks (idx, chunk_id, file_path, language, symbol, start_line, end_line, commit_sha, content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        idx,
                        ch.chunk_id,
                        ch.file_path,
                        ch.language,
                        sym,
                        ch.start_line,
                        ch.end_line,
                        ch.commit_sha,
                        ch.content,
                    ),
                )
                conn.execute(
                    "INSERT INTO chunks_fts (rowid, file_path, symbol, content) VALUES (?, ?, ?, ?)",
                    (idx, ch.file_path, sym, ch.content),
                )
            conn.commit()
        finally:
            conn.close()

        if chunks:
            texts = [
                f"File: {ch.file_path}\nSymbol: {ch.symbol or ''}\n{ch.content[:800]}"
                for ch in chunks
            ]
            vectors = self._embed_batched(texts)
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            normalized = (vectors / norms).astype(np.float32)
        else:
            normalized = np.zeros((0, 1), dtype=np.float32)

        np.save(snapshot_dir / "vectors.npy", normalized)
        (snapshot_dir / "index_meta.json").write_text(
            json.dumps({"chunk_count": len(chunks)}, indent=2),
            encoding="utf-8",
        )

    def _embed_batched(self, texts: list[str], batch_size: int = 25) -> NDArray[np.float32]:
        batches: list[NDArray[np.float32]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            for attempt in range(8):
                try:
                    batches.append(self.embed_fn(batch))
                    break
                except Exception as exc:
                    if "quota" in str(exc).lower() or "429" in str(exc).lower():
                        if attempt < 7:
                            time.sleep(62)
                            continue
                    raise
            if i + batch_size < len(texts):
                time.sleep(16)
        return np.vstack(batches).astype(np.float32)
