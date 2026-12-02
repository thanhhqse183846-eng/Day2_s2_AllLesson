from typing import Literal
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    commit_sha: str | None = None
    ready: bool = False


class SnapshotInfo(BaseModel):
    repo_name: str
    repo_url: str
    branch: str
    commit_sha: str
    indexed_at: str
    file_count: int
    total_bytes: int
    supported_languages: list[str]
    fixed_snapshot_notice: str = (
        "Phiên bản cố định theo 1 commit SHA cho MVP; không hỗ trợ re-index động."
    )
    ready: bool = True


class TreeNode(BaseModel):
    name: str
    path: str
    type: Literal["file", "dir"]
    language: str | None = None
    parser_supported: bool = False
    children: list["TreeNode"] = Field(default_factory=list)


class ModuleNode(BaseModel):
    id: str
    name: str
    path: str
    language: str
    symbols: list[str] = Field(default_factory=list)
    parser_supported: bool = True
    limitation_note: str | None = None


class ModuleEdge(BaseModel):
    source: str
    target: str
    relation_type: Literal["import", "inferred"] = "import"
    evidence_file: str
    evidence_line: int


class ModuleGraph(BaseModel):
    commit_sha: str
    modules: list[ModuleNode]
    edges: list[ModuleEdge]


class FileContentResponse(BaseModel):
    path: str
    commit_sha: str
    language: str
    parser_supported: bool
    total_lines: int
    lines: list[str]


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class VerifiedCitation(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    commit_sha: str
    snippet: str = ""


class ChatResponse(BaseModel):
    answer: str
    citations: list[VerifiedCitation] = Field(default_factory=list)
    commit_sha: str
    abstained: bool = False
    retrieval_count: int = 0
