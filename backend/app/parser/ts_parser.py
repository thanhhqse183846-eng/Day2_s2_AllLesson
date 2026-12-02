from dataclasses import dataclass, field
from pathlib import Path

from tree_sitter import Language, Node, Parser
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript


@dataclass(frozen=True)
class ImportEvidence:
    target: str
    line: int


@dataclass(frozen=True)
class CodeChunk:
    chunk_id: str
    file_path: str
    language: str
    symbol: str | None
    start_line: int
    end_line: int
    commit_sha: str
    content: str


@dataclass(frozen=True)
class ParseOutput:
    rel_path: str
    language: str
    parser_supported: bool
    symbols: list[str] = field(default_factory=list)
    imports: list[ImportEvidence] = field(default_factory=list)
    chunks: list[CodeChunk] = field(default_factory=list)


_LANGUAGES: dict[str, Language] = {
    "python": Language(tree_sitter_python.language()),
    "javascript": Language(tree_sitter_javascript.language()),
    "typescript": Language(tree_sitter_typescript.language_typescript()),
    "tsx": Language(tree_sitter_typescript.language_tsx()),
}


def _get_language_key(rel_path: str, language: str) -> str | None:
    if language == "python":
        return "python"
    if language == "javascript":
        return "javascript"
    if language == "typescript":
        return "tsx" if Path(rel_path).suffix.lower() == ".tsx" else "typescript"
    return None


def _node_text(node: Node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _extract_python(
    root: Node,
    source_bytes: bytes,
    lines: list[str],
    rel_path: str,
    commit_sha: str,
) -> tuple[list[str], list[ImportEvidence], list[CodeChunk]]:
    symbols: list[str] = []
    imports: list[ImportEvidence] = []
    chunks: list[CodeChunk] = []

    def walk(node: Node) -> None:
        if node.type in {"function_definition", "class_definition"}:
            name_node = node.child_by_field_name("name")
            sym = _node_text(name_node, source_bytes) if name_node else None
            if sym:
                symbols.append(sym)
            start_line = node.start_point[0] + 1
            end_line = node.end_point[0] + 1
            if node.parent and node.parent.type == "module":
                snippet = "\n".join(lines[start_line - 1 : end_line])
                chunks.append(
                    CodeChunk(
                        chunk_id=f"{rel_path}:{start_line}-{end_line}",
                        file_path=rel_path,
                        language="python",
                        symbol=sym,
                        start_line=start_line,
                        end_line=end_line,
                        commit_sha=commit_sha,
                        content=snippet,
                    )
                )
        elif node.type == "import_from_statement":
            mod_node = node.child_by_field_name("module_name")
            if mod_node:
                imports.append(
                    ImportEvidence(
                        target=_node_text(mod_node, source_bytes),
                        line=node.start_point[0] + 1,
                    )
                )
        elif node.type == "import_statement":
            for child in node.children:
                if child.type == "dotted_name":
                    imports.append(
                        ImportEvidence(
                            target=_node_text(child, source_bytes),
                            line=node.start_point[0] + 1,
                        )
                    )
        for child in node.children:
            walk(child)

    walk(root)
    return symbols, imports, chunks


def _extract_js_ts(
    root: Node,
    source_bytes: bytes,
    lines: list[str],
    rel_path: str,
    language: str,
    commit_sha: str,
) -> tuple[list[str], list[ImportEvidence], list[CodeChunk]]:
    symbols: list[str] = []
    imports: list[ImportEvidence] = []
    chunks: list[CodeChunk] = []

    def walk(node: Node) -> None:
        if node.type in {"function_declaration", "class_declaration"}:
            name_node = node.child_by_field_name("name")
            sym = _node_text(name_node, source_bytes) if name_node else None
            if sym:
                symbols.append(sym)
            start_line = node.start_point[0] + 1
            end_line = node.end_point[0] + 1
            snippet = "\n".join(lines[start_line - 1 : end_line])
            chunks.append(
                CodeChunk(
                    chunk_id=f"{rel_path}:{start_line}-{end_line}",
                    file_path=rel_path,
                    language=language,
                    symbol=sym,
                    start_line=start_line,
                    end_line=end_line,
                    commit_sha=commit_sha,
                    content=snippet,
                )
            )
        elif node.type == "import_statement":
            src_node = node.child_by_field_name("source")
            if src_node:
                target = _node_text(src_node, source_bytes).strip("'\"")
                imports.append(
                    ImportEvidence(target=target, line=node.start_point[0] + 1)
                )
        for child in node.children:
            walk(child)

    walk(root)
    return symbols, imports, chunks


def _fallback_line_chunks(
    rel_path: str,
    language: str,
    lines: list[str],
    commit_sha: str,
    window: int = 80,
) -> list[CodeChunk]:
    if not lines:
        return []
    chunks: list[CodeChunk] = []
    for idx in range(0, len(lines), window):
        start_line = idx + 1
        end_line = min(idx + window, len(lines))
        chunks.append(
            CodeChunk(
                chunk_id=f"{rel_path}:{start_line}-{end_line}",
                file_path=rel_path,
                language=language,
                symbol=None,
                start_line=start_line,
                end_line=end_line,
                commit_sha=commit_sha,
                content="\n".join(lines[start_line - 1 : end_line]),
            )
        )
    return chunks


def parse_file_chunks(
    rel_path: str,
    content: str,
    language: str,
    parser_supported: bool,
    commit_sha: str,
) -> ParseOutput:
    """Parse Python/JS/TS statically with Tree-sitter; fall back to line windows for other files."""
    lines = content.splitlines()
    is_test_file = rel_path.startswith("tests/") or "/tests/" in rel_path
    lang_key = _get_language_key(rel_path, language) if (parser_supported and not is_test_file) else None
    if not lang_key or lang_key not in _LANGUAGES:
        return ParseOutput(
            rel_path=rel_path,
            language=language,
            parser_supported=False if not parser_supported else True,
            symbols=[],
            imports=[],
            chunks=_fallback_line_chunks(rel_path, language, lines, commit_sha, window=250 if is_test_file else 80),
        )

    parser = Parser(_LANGUAGES[lang_key])
    source_bytes = content.encode("utf-8")
    tree = parser.parse(source_bytes)

    if lang_key == "python":
        symbols, imports, chunks = _extract_python(
            tree.root_node, source_bytes, lines, rel_path, commit_sha
        )
    else:
        symbols, imports, chunks = _extract_js_ts(
            tree.root_node, source_bytes, lines, rel_path, language, commit_sha
        )

    if not chunks and lines:
        chunks = _fallback_line_chunks(rel_path, language, lines, commit_sha)

    return ParseOutput(
        rel_path=rel_path,
        language=language,
        parser_supported=True,
        symbols=list(dict.fromkeys(symbols)),
        imports=imports,
        chunks=chunks,
    )
