import { z } from "zod";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";

export const HealthSchema = z.object({
  status: z.literal("ok"),
  commit_sha: z.string().nullable(),
  ready: z.boolean(),
});

export type HealthResponse = z.infer<typeof HealthSchema>;

export const apiClient = {
  async getHealth(): Promise<HealthResponse> {
    const res = await fetch(`${API_BASE}/api/health`);
    if (!res.ok) {
      throw new Error(`Lỗi kết nối máy chủ (${res.status})`);
    }
    const json: unknown = await res.json();
    return HealthSchema.parse(json);
  },
};
