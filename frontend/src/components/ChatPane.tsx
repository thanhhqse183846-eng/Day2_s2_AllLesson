import { useState, type FormEvent } from "react";
import { Send, Bot, User, FileText, AlertTriangle, ShieldAlert } from "lucide-react";
import type { ChatResponse, VerifiedCitation } from "../types/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "error";
  content: string;
  citations?: VerifiedCitation[];
  commitSha?: string;
  abstained?: boolean;
}

interface ChatPaneProps {
  messages: ChatMessage[];
  sending: boolean;
  onSendQuestion: (question: string) => Promise<void>;
  onOpenCitation: (citation: VerifiedCitation) => void;
}

export function ChatPane({
  messages,
  sending,
  onSendQuestion,
  onOpenCitation,
}: ChatPaneProps) {
  const [input, setInput] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const q = input.trim();
    if (!q || sending) return;
    setInput("");
    await onSendQuestion(q);
  }

  return (
    <section className="flex flex-col h-full border-r border-slate-800 bg-slate-950 overflow-hidden">
      <div className="px-4 py-2.5 border-b border-slate-800 text-xs font-medium text-slate-300 flex items-center justify-between">
        <span>Hỏi đáp AI về Repository</span>
        <span className="text-[11px] text-slate-500">Chỉ trả lời dựa trên mã nguồn truy xuất</span>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-4 text-xs text-slate-300 space-y-2">
            <p className="font-medium text-slate-100">Gợi ý câu hỏi bắt đầu:</p>
            <ul className="list-disc pl-4 space-y-1 text-slate-400">
              <li>Cấu trúc tổng thể của repository này gồm những module chính nào?</li>
              <li>Luồng xử lý request đi qua những file và hàm nào?</li>
              <li>Middleware hoặc routing được đăng ký ở đâu?</li>
            </ul>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`rounded-lg p-3 text-sm ${
              msg.role === "user"
                ? "bg-sky-950/60 border border-sky-800/60 ml-6"
                : msg.role === "error"
                  ? "bg-rose-950/60 border border-rose-800 text-rose-200 mr-6"
                  : "bg-slate-900/80 border border-slate-800 mr-6"
            }`}
          >
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-1.5">
              {msg.role === "user" ? (
                <>
                  <User className="h-3.5 w-3.5 text-sky-400" />
                  <span>Bạn</span>
                </>
              ) : msg.role === "error" ? (
                <>
                  <AlertTriangle className="h-3.5 w-3.5 text-rose-400" />
                  <span>Lỗi hệ thống</span>
                </>
              ) : (
                <>
                  <Bot className="h-3.5 w-3.5 text-emerald-400" />
                  <span>Trợ lý SPEC-20</span>
                  {msg.commitSha && (
                    <span className="font-mono text-[10px] text-slate-500">
                      @ {msg.commitSha.slice(0, 7)}
                    </span>
                  )}
                </>
              )}
            </div>

            {msg.abstained && (
              <div className="mb-2 flex items-center gap-1.5 rounded bg-amber-950/60 border border-amber-800/70 px-2 py-1 text-xs text-amber-300">
                <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
                <span>Thiếu bằng chứng xác thực trong mã nguồn</span>
              </div>
            )}

            <div className="whitespace-pre-wrap leading-relaxed text-slate-100 text-[13px]">
              {msg.content}
            </div>

            {msg.citations && msg.citations.length > 0 && (
              <div className="mt-3 pt-2 border-t border-slate-800 flex flex-wrap gap-1.5">
                {msg.citations.map((cit, idx) => (
                  <button
                    key={`${cit.file_path}:${cit.start_line}-${cit.end_line}-${idx}`}
                    type="button"
                    onClick={() => onOpenCitation(cit)}
                    className="inline-flex items-center gap-1 rounded bg-slate-800 hover:bg-sky-900/70 border border-slate-700 hover:border-sky-600 px-2 py-1 text-[11px] font-mono text-sky-300 transition"
                  >
                    <FileText className="h-3 w-3" />
                    {cit.file_path}:{cit.start_line}-{cit.end_line}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}

        {sending && (
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs text-slate-400">
            Đang truy xuất mã nguồn và phân tích bằng AI...
          </div>
        )}
      </div>

      <form onSubmit={handleSubmit} className="p-3 border-t border-slate-800 bg-slate-900/60 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Đặt câu hỏi về cấu trúc, module hoặc luồng xử lý..."
          maxLength={1000}
          className="flex-1 rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex items-center gap-1.5 rounded-md bg-sky-600 hover:bg-sky-500 disabled:opacity-40 px-4 py-2 text-sm font-medium text-white transition"
        >
          <Send className="h-4 w-4" />
          Gửi
        </button>
      </form>
    </section>
  );
}

export type { ChatResponse };
