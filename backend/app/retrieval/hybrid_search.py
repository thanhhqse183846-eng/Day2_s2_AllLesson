from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import numpy as np
from numpy.typing import NDArray

from app.retrieval.index_builder import EmbedFn


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    file_path: str
    language: str
    symbol: str | None
    start_line: int
    end_line: int
    commit_sha: str
    content: str
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]
    has_sufficient_evidence: bool


_TOKEN_RE = re.compile(r"[A-Za-z0-9_]{2,}")


class HybridSearcher:
    """Combines SQLite FTS5 keyword matches and cosine vector similarity via RRF."""

    def __init__(
        self,
        snapshot_dir: Path,
        embed_fn: EmbedFn,
        min_semantic_score: float = 0.25,
    ) -> None:
        self.snapshot_dir = snapshot_dir
        self.embed_fn = embed_fn
        self.min_semantic_score = min_semantic_score
        self.db_path = snapshot_dir / "fts.db"
        self.vectors_path = snapshot_dir / "vectors.npy"

    def search(self, query: str, top_k: int = 8) -> RetrievalResult:
        if not self.db_path.exists() or not self.vectors_path.exists():
            return RetrievalResult(chunks=[], has_sufficient_evidence=False)

        vectors: NDArray[np.float32] = np.load(self.vectors_path)
        if vectors.shape[0] == 0:
            return RetrievalResult(chunks=[], has_sufficient_evidence=False)

        fts_ranks = self._fts_search(query, limit=top_k * 2)
        sem_scores = self._semantic_scores(query, vectors)
        sem_order = np.argsort(-sem_scores)[: top_k * 2]

        rrf_scores: dict[int, float] = {}
        k_const = 60.0
        for rank, row_idx in enumerate(fts_ranks):
            rrf_scores[row_idx] = rrf_scores.get(row_idx, 0.0) + 1.0 / (k_const + rank + 1)

        max_sem = float(np.max(sem_scores)) if sem_scores.size > 0 else 0.0
        for rank, row_idx_np in enumerate(sem_order):
            row_idx = int(row_idx_np)
            if float(sem_scores[row_idx]) > 0.0:
                rrf_scores[row_idx] = rrf_scores.get(row_idx, 0.0) + 1.0 / (k_const + rank + 1)

        has_fts = len(fts_ranks) > 0
        if not has_fts and max_sem < self.min_semantic_score:
            return RetrievalResult(chunks=[], has_sufficient_evidence=False)

        ranked_ids = sorted(rrf_scores.keys(), key=lambda i: rrf_scores[i], reverse=True)[:top_k]
        chunks = self._load_chunks(ranked_ids, rrf_scores)
        return RetrievalResult(chunks=chunks, has_sufficient_evidence=len(chunks) > 0)

    def _fts_search(self, query: str, limit: int) -> list[int]:
        tokens = _TOKEN_RE.findall(query)
        if not tokens:
            return []
        fts_query = " OR ".join(dict.fromkeys(tokens[:12]))
        conn = sqlite3.connect(str(self.db_path))
        try:
            rows = conn.execute(
                "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY rank LIMIT ?",
                (fts_query, limit),
            ).fetchall()
            return [int(r[0]) for r in rows]
        except sqlite3.OperationalError:
            return []
        finally:
            conn.close()

    def _semantic_scores(self, query: str, vectors: NDArray[np.float32]) -> NDArray[np.float32]:
        q_vec = self.embed_fn([query]).astype(np.float32)
        q_norm = np.linalg.norm(q_vec, axis=1, keepdims=True)
        q_norm = np.where(q_norm == 0, 1.0, q_norm)
        q_unit = q_vec / q_norm
        sims: NDArray[np.float32] = (vectors @ q_unit.T).reshape(-1)
        return sims

    def _load_chunks(
        self, indices: list[int], scores: dict[int, float]
    ) -> list[RetrievedChunk]:
        if not indices:
            return []
        placeholders = ",".join("?" for _ in indices)
        conn = sqlite3.connect(str(self.db_path))
        try:
            rows = conn.execute(
                f"""
                SELECT idx, chunk_id, file_path, language, symbol, start_line, end_line, commit_sha, content
                FROM chunks WHERE idx IN ({placeholders})
                """,
                tuple(indices),
            ).fetchall()
        finally:
            conn.close()

        by_idx = {int(r[0]): r for r in rows}
        results: list[RetrievedChunk] = []
        for idx in indices:
            r = by_idx.get(idx)
            if not r:
                continue
            results.append(
                RetrievedChunk(
                    chunk_id=str(r[1]),
                    file_path=str(r[2]),
                    language=str(r[3]),
                    symbol=str(r[4]) if r[4] else None,
                    start_line=int(r[5]),
                    end_line=int(r[6]),
                    commit_sha=str(r[7]),
                    content=str(r[8]),
                    score=float(scores.get(idx, 0.0)),
                )
            )
        return results
