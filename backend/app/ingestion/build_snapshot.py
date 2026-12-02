from pathlib import Path

from app.ai.llm_client import embed_texts_gemini
from app.config import settings
from app.ingestion.repo_loader import load_fixed_snapshot
from app.ingestion.secret_filter import filter_repository_files
from app.ingestion.snapshot_store import SnapshotStore
from app.parser.module_mapper import build_module_graph
from app.parser.ts_parser import CodeChunk, ParseOutput, parse_file_chunks
from app.retrieval.index_builder import IndexBuilder


def build_snapshot_index(force_rebuild: bool = False) -> SnapshotStore:
    """Ingest, sanitize, parse, and index the configured fixed-commit repository."""
    store = SnapshotStore(
        base_dir=settings.snapshot_base_dir,
        commit_sha=settings.sample_commit_sha,
    )
    if store.is_ready() and not force_rebuild:
        return store

    loaded = load_fixed_snapshot(
        repo_url=settings.sample_repo_url,
        branch=settings.sample_branch,
        commit_sha=settings.sample_commit_sha,
        target_dir=settings.snapshot_base_dir,
    )
    filtered = filter_repository_files(
        loaded.workspace_dir,
        max_files=settings.max_files,
        max_bytes=settings.max_total_bytes,
    )

    store.sanitized_dir.mkdir(parents=True, exist_ok=True)
    parsed_outputs: list[ParseOutput] = []
    all_chunks: list[CodeChunk] = []
    file_entries: list[dict[str, object]] = []
    langs: set[str] = set()

    for vf in filtered.valid_files:
        dest = store.sanitized_dir / vf.rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(vf.sanitized_content, encoding="utf-8")

        parsed = parse_file_chunks(
            rel_path=vf.rel_path,
            content=vf.sanitized_content,
            language=vf.language,
            parser_supported=vf.parser_supported,
            commit_sha=loaded.commit_sha,
        )
        parsed_outputs.append(parsed)
        all_chunks.extend(parsed.chunks)
        langs.add(vf.language)
        file_entries.append(
            {
                "rel_path": vf.rel_path,
                "language": vf.language,
                "parser_supported": vf.parser_supported,
                "size_bytes": vf.size_bytes,
                "secrets_redacted_count": vf.secrets_redacted_count,
            }
        )

    graph = build_module_graph(parsed_outputs, commit_sha=loaded.commit_sha)
    IndexBuilder(embed_fn=embed_texts_gemini).build(all_chunks, store.snapshot_dir)

    store.save_metadata(
        {
            "repo_name": loaded.repo_name,
            "repo_url": loaded.repo_url,
            "branch": loaded.branch,
            "commit_sha": loaded.commit_sha,
            "indexed_at": loaded.loaded_at,
            "file_count": len(filtered.valid_files),
            "total_bytes": filtered.total_bytes,
            "excluded_count": len(filtered.excluded_paths),
            "supported_languages": sorted(langs),
            "ready": True,
            "files": file_entries,
            "modules": [m.model_dump() for m in graph.modules],
            "edges": [e.model_dump() for e in graph.edges],
        }
    )
    return store


if __name__ == "__main__":
    s = build_snapshot_index()
    info = s.get_snapshot_info()
    print(
        f"Snapshot ready: {info.repo_name} @ {info.commit_sha[:7]} "
        f"({info.file_count} files, {info.total_bytes} bytes)"
    )
