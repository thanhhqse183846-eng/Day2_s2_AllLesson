from pathlib import Path
from typing import Any

from app.parser.ts_parser import ParseOutput
from app.schemas import ModuleEdge, ModuleGraph, ModuleNode, TreeNode


def _module_name_from_path(rel_path: str) -> str:
    no_ext = rel_path.rsplit(".", 1)[0]
    return no_ext.replace("/", ".")


def build_module_graph(parsed_files: list[ParseOutput], commit_sha: str) -> ModuleGraph:
    """Build module nodes and evidence-backed import edges without inventing unsupported modules."""
    modules: list[ModuleNode] = []
    name_to_path: dict[str, str] = {}

    for pf in parsed_files:
        mod_name = _module_name_from_path(pf.rel_path)
        name_to_path[mod_name] = pf.rel_path
        if mod_name.endswith(".__init__"):
            name_to_path[mod_name.removesuffix(".__init__")] = pf.rel_path

        limitation = (
            None
            if pf.parser_supported
            else f"Ngôn ngữ '{pf.language}' chưa hỗ trợ phân tích AST/symbol trong MVP."
        )
        modules.append(
            ModuleNode(
                id=pf.rel_path,
                name=mod_name,
                path=pf.rel_path,
                language=pf.language,
                symbols=pf.symbols,
                parser_supported=pf.parser_supported,
                limitation_note=limitation,
            )
        )

    edges: list[ModuleEdge] = []
    for pf in parsed_files:
        for imp in pf.imports:
            target_path = name_to_path.get(imp.target)
            if target_path and target_path != pf.rel_path:
                edges.append(
                    ModuleEdge(
                        source=pf.rel_path,
                        target=target_path,
                        relation_type="import",
                        evidence_file=pf.rel_path,
                        evidence_line=imp.line,
                    )
                )

    return ModuleGraph(commit_sha=commit_sha, modules=modules, edges=edges)


def build_file_tree(files: list[dict[str, Any]]) -> list[TreeNode]:
    """Construct nested TreeNode hierarchy from flat validated file metadata."""
    root_children: dict[str, Any] = {}

    for f in sorted(files, key=lambda x: str(x["rel_path"])):
        rel = str(f["rel_path"])
        parts = Path(rel).parts
        cursor = root_children
        for idx, part in enumerate(parts):
            is_last = idx == len(parts) - 1
            if is_last:
                cursor[part] = TreeNode(
                    name=part,
                    path=rel,
                    type="file",
                    language=str(f.get("language", "text")),
                    parser_supported=bool(f.get("parser_supported", False)),
                )
            else:
                if part not in cursor or isinstance(cursor[part], TreeNode):
                    cursor[part] = {"__dir_path__": "/".join(parts[: idx + 1]), "__children__": {}}
                cursor = cursor[part]["__children__"]

    def to_nodes(mapping: dict[str, Any]) -> list[TreeNode]:
        dirs: list[TreeNode] = []
        leaf_files: list[TreeNode] = []
        for name, val in sorted(mapping.items()):
            if isinstance(val, TreeNode):
                leaf_files.append(val)
            else:
                dirs.append(
                    TreeNode(
                        name=name,
                        path=str(val["__dir_path__"]),
                        type="dir",
                        children=to_nodes(val["__children__"]),
                    )
                )
        return [*dirs, *leaf_files]

    return to_nodes(root_children)
