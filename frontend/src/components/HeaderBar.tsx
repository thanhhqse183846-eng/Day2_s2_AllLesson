import { GitBranch, GitCommit, Lock, CheckCircle2, AlertTriangle } from "lucide-react";
import type { SnapshotInfo } from "../types/api";

interface HeaderBarProps {
  snapshot: SnapshotInfo | null;
  error: string | null;
}

export function HeaderBar({ snapshot, error }: HeaderBarProps) {
  return (
    <header className="border-b border-slate-800 bg-slate-900/90 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-3">
        <span className="font-semibold text-slate-100 tracking-tight">
          SPEC-20 · Trợ lý Đọc hiểu Repository
        </span>
        {snapshot && (
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-300">
            <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 font-mono">
              {snapshot.repo_name}
            </span>
            <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 font-mono">
              <GitBranch className="h-3.5 w-3.5 text-sky-400" />
              {snapshot.branch}
            </span>
            <span
              className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 font-mono"
              title={snapshot.commit_sha}
            >
              <GitCommit className="h-3.5 w-3.5 text-emerald-400" />
              {snapshot.commit_sha.slice(0, 7)}
            </span>
            <span className="text-slate-400">{snapshot.file_count} file hợp lệ</span>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 text-xs">
        {error ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-rose-950/80 border border-rose-800 px-2.5 py-1 text-rose-300">
            <AlertTriangle className="h-3.5 w-3.5" />
            Lỗi snapshot
          </span>
        ) : snapshot?.ready ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-950/70 border border-emerald-800 px-2.5 py-1 text-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Sẵn sàng
          </span>
        ) : (
          <span className="rounded-full bg-slate-800 px-2.5 py-1 text-slate-400">
            Đang tải...
          </span>
        )}
        <span
          className="inline-flex items-center gap-1 rounded-full bg-slate-800 px-2.5 py-1 text-slate-300"
          title={snapshot?.fixed_snapshot_notice ?? "Snapshot cố định theo 1 commit SHA"}
        >
          <Lock className="h-3 w-3 text-amber-400" />
          Phiên bản cố định
        </span>
      </div>
    </header>
  );
}
