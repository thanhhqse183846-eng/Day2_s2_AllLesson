import { useState } from "react";
import { ChevronDown, ChevronRight, FileCode2, Folder, Layers, AlertCircle } from "lucide-react";
import type { ModuleGraph, TreeNode } from "../types/api";

interface ExplorerPaneProps {
  tree: TreeNode[];
  modules: ModuleGraph | null;
  selectedPath: string | null;
  loading: boolean;
  error: string | null;
  onSelectFile: (path: string) => void;
}

function TreeBranch({
  node,
  selectedPath,
  onSelectFile,
  depth = 0,
}: {
  node: TreeNode;
  selectedPath: string | null;
  onSelectFile: (path: string) => void;
  depth?: number;
}) {
  const [open, setOpen] = useState(depth < 1);

  if (node.type === "dir") {
    return (
      <div>
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="w-full flex items-center gap-1.5 py-1 px-2 text-left text-xs text-slate-300 hover:bg-slate-800/70 rounded"
          style={{ paddingLeft: `${depth * 12 + 8}px` }}
        >
          {open ? <ChevronDown className="h-3.5 w-3.5 shrink-0" /> : <ChevronRight className="h-3.5 w-3.5 shrink-0" />}
          <Folder className="h-3.5 w-3.5 text-amber-400 shrink-0" />
          <span className="truncate">{node.name}</span>
        </button>
        {open &&
          node.children.map((child) => (
            <TreeBranch
              key={child.path}
              node={child}
              selectedPath={selectedPath}
              onSelectFile={onSelectFile}
              depth={depth + 1}
            />
          ))}
      </div>
    );
  }

  const active = selectedPath === node.path;
  return (
    <button
      type="button"
      onClick={() => onSelectFile(node.path)}
      className={`w-full flex items-center gap-1.5 py-1 px-2 text-left text-xs rounded ${
        active
          ? "bg-sky-950/80 text-sky-300 border border-sky-800/70"
          : "text-slate-300 hover:bg-slate-800/70"
      }`}
      style={{ paddingLeft: `${depth * 12 + 24}px` }}
    >
      <FileCode2 className="h-3.5 w-3.5 text-sky-400 shrink-0" />
      <span className="truncate">{node.name}</span>
      {!node.parser_supported && (
        <span className="ml-auto text-[10px] text-slate-500 shrink-0">Chỉ đọc</span>
      )}
    </button>
  );
}

export function ExplorerPane({
  tree,
  modules,
  selectedPath,
  loading,
  error,
  onSelectFile,
}: ExplorerPaneProps) {
  const [tab, setTab] = useState<"tree" | "modules">("tree");

  return (
    <section className="flex flex-col h-full border-r border-slate-800 bg-slate-900/40 overflow-hidden">
      <div className="flex border-b border-slate-800 text-xs font-medium">
        <button
          type="button"
          onClick={() => setTab("tree")}
          className={`flex-1 py-2.5 px-3 flex items-center justify-center gap-1.5 ${
            tab === "tree" ? "border-b-2 border-sky-400 text-sky-300 bg-slate-900/60" : "text-slate-400"
          }`}
        >
          <Folder className="h-3.5 w-3.5" />
          Cây thư mục
        </button>
        <button
          type="button"
          onClick={() => setTab("modules")}
          className={`flex-1 py-2.5 px-3 flex items-center justify-center gap-1.5 ${
            tab === "modules" ? "border-b-2 border-sky-400 text-sky-300 bg-slate-900/60" : "text-slate-400"
          }`}
        >
          <Layers className="h-3.5 w-3.5" />
          Bản đồ Module
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {loading && <p className="p-3 text-xs text-slate-400">Đang tải cấu trúc mã nguồn...</p>}
        {error && (
          <div className="p-3 rounded bg-rose-950/60 border border-rose-800 text-xs text-rose-300 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {!loading && !error && tab === "tree" && (
          tree.length === 0 ? (
            <p className="p-3 text-xs text-slate-500">Không có tệp hợp lệ trong snapshot.</p>
          ) : (
            tree.map((node) => (
              <TreeBranch
                key={node.path}
                node={node}
                selectedPath={selectedPath}
                onSelectFile={onSelectFile}
              />
            ))
          )
        )}
        {!loading && !error && tab === "modules" && (
          <div className="space-y-2">
            {!modules || modules.modules.length === 0 ? (
              <p className="p-3 text-xs text-slate-500">Chưa nhận diện được module nào.</p>
            ) : (
              modules.modules.map((mod) => (
                <button
                  key={mod.id}
                  type="button"
                  onClick={() => onSelectFile(mod.path)}
                  className="w-full text-left p-2.5 rounded border border-slate-800 bg-slate-900/70 hover:border-sky-700/70 transition"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-mono text-sky-300 truncate">{mod.name}</span>
                    <span className="text-[10px] rounded bg-slate-800 px-1.5 py-0.5 text-slate-400">
                      {mod.language}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 truncate mt-0.5">{mod.path}</p>
                  {mod.symbols.length > 0 && (
                    <p className="text-[11px] text-slate-300 mt-1 truncate">
                      Symbols: {mod.symbols.slice(0, 5).join(", ")}
                    </p>
                  )}
                  {mod.limitation_note && (
                    <p className="text-[11px] text-amber-400 mt-1">{mod.limitation_note}</p>
                  )}
                </button>
              ))
            )}
          </div>
        )}
      </div>
    </section>
  );
}
