import { z } from "zod";
import type {
  ChatResponse,
  FileContentResponse,
  HealthResponse,
  ModuleGraph,
  SnapshotInfo,
  TreeNode,
} from "../types/api";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";

const HealthSchema = z.object({
  status: z.literal("ok"),
  commit_sha: z.string().nullable(),
  ready: z.boolean(),
});

const SnapshotSchema = z.object({
  repo_name: z.string(),
  repo_url: z.string(),
  branch: z.string(),
  commit_sha: z.string(),
  indexed_at: z.string(),
  file_count: z.number(),
  total_bytes: z.number(),
  supported_languages: z.array(z.string()),
  fixed_snapshot_notice: z.string(),
  ready: z.boolean(),
});

const TreeNodeSchema: z.ZodType<TreeNode> = z.lazy(() =>
  z.object({
    name: z.string(),
    path: z.string(),
    type: z.enum(["file", "dir"]),
    language: z.string().nullable(),
    parser_supported: z.boolean(),
    children: z.array(TreeNodeSchema),
  })
);

const ModuleGraphSchema = z.object({
  commit_sha: z.string(),
  modules: z.array(
    z.object({
      id: z.string(),
      name: z.string(),
      path: z.string(),
      language: z.string(),
      symbols: z.array(z.string()),
      parser_supported: z.boolean(),
      limitation_note: z.string().nullable(),
    })
  ),
  edges: z.array(
    z.object({
      source: z.string(),
      target: z.string(),
      relation_type: z.enum(["import", "inferred"]),
      evidence_file: z.string(),
      evidence_line: z.number(),
    })
  ),
});

const FileContentSchema = z.object({
  path: z.string(),
  commit_sha: z.string(),
  language: z.string(),
  parser_supported: z.boolean(),
  total_lines: z.number(),
  lines: z.array(z.string()),
});

const ChatResponseSchema = z.object({
  answer: z.string(),
  citations: z.array(
    z.object({
      file_path: z.string(),
      start_line: z.number(),
      end_line: z.number(),
      commit_sha: z.string(),
      snippet: z.string(),
    })
  ),
  commit_sha: z.string(),
  abstained: z.boolean(),
  retrieval_count: z.number(),
});

async function fetchJson<T>(url: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let detail = `Lỗi máy chủ (${res.status})`;
    try {
      const errBody = (await res.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // ignore non-JSON error
    }
    throw new Error(detail);
  }
  const data: unknown = await res.json();
  return schema.parse(data);
}

export const apiClient = {
  getHealth(): Promise<HealthResponse> {
    return fetchJson(`${API_BASE}/api/health`, HealthSchema);
  },
  getSnapshot(): Promise<SnapshotInfo> {
    return fetchJson(`${API_BASE}/api/snapshot`, SnapshotSchema);
  },
  getTree(): Promise<TreeNode[]> {
    return fetchJson(`${API_BASE}/api/tree`, z.array(TreeNodeSchema));
  },
  getModules(): Promise<ModuleGraph> {
    return fetchJson(`${API_BASE}/api/modules`, ModuleGraphSchema);
  },
  getFileContent(path: string): Promise<FileContentResponse> {
    const qs = new URLSearchParams({ path }).toString();
    return fetchJson(`${API_BASE}/api/files/content?${qs}`, FileContentSchema);
  },
  askQuestion(question: string): Promise<ChatResponse> {
    return fetchJson(`${API_BASE}/api/chat`, ChatResponseSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
  },
};
