export interface HealthResponse {
  status: "ok";
  commit_sha: string | null;
  ready: boolean;
}

export interface SnapshotInfo {
  repo_name: string;
  repo_url: string;
  branch: string;
  commit_sha: string;
  indexed_at: string;
  file_count: number;
  total_bytes: number;
  supported_languages: string[];
  fixed_snapshot_notice: string;
  ready: boolean;
}

export interface TreeNode {
  name: string;
  path: string;
  type: "file" | "dir";
  language: string | null;
  parser_supported: boolean;
  children: TreeNode[];
}

export interface ModuleNode {
  id: string;
  name: string;
  path: string;
  language: string;
  symbols: string[];
  parser_supported: boolean;
  limitation_note: string | null;
}

export interface ModuleEdge {
  source: string;
  target: string;
  relation_type: "import" | "inferred";
  evidence_file: string;
  evidence_line: number;
}

export interface ModuleGraph {
  commit_sha: string;
  modules: ModuleNode[];
  edges: ModuleEdge[];
}

export interface FileContentResponse {
  path: string;
  commit_sha: string;
  language: string;
  parser_supported: boolean;
  total_lines: number;
  lines: string[];
}

export interface VerifiedCitation {
  file_path: string;
  start_line: number;
  end_line: number;
  commit_sha: string;
  snippet: string;
}

export interface ChatResponse {
  answer: string;
  citations: VerifiedCitation[];
  commit_sha: string;
  abstained: boolean;
  retrieval_count: number;
}
