import { useEffect, useRef } from "react";
import { Code2, AlertCircle } from "lucide-react";
import type { FileContentResponse } from "../types/api";

interface CodeViewerPaneProps {
  file: FileContentResponse | null;
  highlightRange: { start: number; end: number } | null;
  loading: boolean;
  error: string | null;
}

export function CodeViewerPane({
  file,
  highlightRange,
  loading,
  error,
}: CodeViewerPaneProps) {
  const firstHighlightRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (firstHighlightRef.current && typeof firstHighlightRef.current.scrollIntoView === "function") {
      firstHighlightRef.current.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  }, [file?.path, highlightRange?.start, highlightRange?.end]);

  return (
    <section className="flex flex-col h-full bg-slate-950 overflow-hidden">
      <div className="px-4 py-2.5 border-b border-slate-800 text-xs flex items-center justify-between gap-2 bg-slate-900/40">
        <div className="flex items-center gap-2 min-w-0">
          <Code2 className="h-4 w-4 text-sky-400 shrink-0" />
          <span className="font-mono text-slate-200 truncate">
            {file ? file.path : "Code Viewer"}
          </span>
        </div>
        {file && (
          <span className="font-mono text-[11px] text-slate-400 shrink-0">
            {file.language} · {file.total_lines} dòng · {file.commit_sha.slice(0, 7)}
          </span>
        )}
      </div>

      <div className="flex-1 overflow-auto font-mono text-xs">
        {loading && <p className="p-4 text-slate-400">Đang tải nội dung tệp...</p>}
        {error && (
          <div className="m-4 p-3 rounded bg-rose-950/60 border border-rose-800 text-rose-300 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {!loading && !error && !file && (
          <p className="p-4 text-slate-500">
            Chọn một tệp ở cây thư mục hoặc bấm vào dẫn chiếu trong câu trả lời AI để xem mã nguồn.
          </p>
        )}
        {!loading && !error && file && (
          <div className="py-2">
            {file.lines.map((line, idx) => {
              const lineNum = idx + 1;
              const isHighlighted =
                highlightRange !== null &&
                lineNum >= highlightRange.start &&
                lineNum <= highlightRange.end;
              const isFirst = highlightRange !== null && lineNum === highlightRange.start;

              return (
                <div
                  key={lineNum}
                  ref={isFirst ? firstHighlightRef : undefined}
                  data-line={lineNum}
                  className={`flex px-3 leading-5 ${
                    isHighlighted
                      ? "bg-amber-500/20 border-l-2 border-amber-400"
                      : "hover:bg-slate-900/70"
                  }`}
                >
                  <span className="w-11 shrink-0 select-none text-right pr-3 text-slate-600">
                    {lineNum}
                  </span>
                  <pre className="whitespace-pre text-slate-200 overflow-x-visible">{line || " "}</pre>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
