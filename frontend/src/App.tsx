import { useEffect, useState } from "react";
import { apiClient, type HealthResponse } from "./api/client";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .getHealth()
      .then(setHealth)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Không thể kết nối backend");
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6">
      <h1 className="text-xl font-semibold">SPEC-20 — Trợ lý Đọc hiểu Repository</h1>
      {error && <p className="mt-2 text-rose-400">{error}</p>}
      {health && (
        <p className="mt-2 text-emerald-400">
          Trạng thái máy chủ: {health.status} (Sẵn sàng: {health.ready ? "Có" : "Chưa"})
        </p>
      )}
    </div>
  );
}
