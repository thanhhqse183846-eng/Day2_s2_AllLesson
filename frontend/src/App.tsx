import { useEffect, useState } from "react";
import { apiClient } from "./api/client";
import { ChatPane, type ChatMessage } from "./components/ChatPane";
import { CodeViewerPane } from "./components/CodeViewerPane";
import { ExplorerPane } from "./components/ExplorerPane";
import { HeaderBar } from "./components/HeaderBar";
import type {
  FileContentResponse,
  ModuleGraph,
  SnapshotInfo,
  TreeNode,
  VerifiedCitation,
} from "./types/api";

export default function App() {
  const [snapshot, setSnapshot] = useState<SnapshotInfo | null>(null);
  const [snapshotError, setSnapshotError] = useState<string | null>(null);

  const [tree, setTree] = useState<TreeNode[]>([]);
  const [modules, setModules] = useState<ModuleGraph | null>(null);
  const [explorerLoading, setExplorerLoading] = useState(true);
  const [explorerError, setExplorerError] = useState<string | null>(null);

  const [activeFile, setActiveFile] = useState<FileContentResponse | null>(null);
  const [highlightRange, setHighlightRange] = useState<{ start: number; end: number } | null>(null);
  const [fileLoading, setFileLoading] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sending, setSending] = useState(false);
  const [mobileTab, setMobileTab] = useState<"explorer" | "chat" | "code">("chat");

  useEffect(() => {
    let active = true;
    Promise.all([apiClient.getSnapshot(), apiClient.getTree(), apiClient.getModules()])
      .then(([snap, treeData, modData]) => {
        if (!active) return;
        setSnapshot(snap);
        setTree(treeData);
        setModules(modData);
      })
      .catch((err: unknown) => {
        if (!active) return;
        const msg = err instanceof Error ? err.message : "Không thể tải snapshot từ backend";
        setSnapshotError(msg);
        setExplorerError(msg);
      })
      .finally(() => {
        if (active) setExplorerLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function openFile(path: string, range: { start: number; end: number } | null = null) {
    setFileLoading(true);
    setFileError(null);
    setHighlightRange(range);
    setMobileTab("code");
    try {
      const content = await apiClient.getFileContent(path);
      setActiveFile(content);
    } catch (err: unknown) {
      setFileError(err instanceof Error ? err.message : "Không thể đọc tệp");
    } finally {
      setFileLoading(false);
    }
  }

  async function handleSendQuestion(question: string) {
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: question,
    };
    setMessages((prev) => [...prev, userMsg]);
    setSending(true);
    try {
      const res = await apiClient.askQuestion(question);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: res.answer,
          citations: res.citations,
          commitSha: res.commit_sha,
          abstained: res.abstained,
        },
      ]);
    } catch (err: unknown) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "error",
          content: err instanceof Error ? err.message : "Lỗi khi gọi trợ lý AI",
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  function handleOpenCitation(cit: VerifiedCitation) {
    void openFile(cit.file_path, { start: cit.start_line, end: cit.end_line });
  }

  return (
    <div className="h-screen flex flex-col bg-slate-950 text-slate-100">
      <HeaderBar snapshot={snapshot} error={snapshotError} />

      <div className="flex lg:hidden border-b border-slate-800 bg-slate-900 text-xs">
        <button
          type="button"
          onClick={() => setMobileTab("explorer")}
          className={`flex-1 py-2 ${mobileTab === "explorer" ? "text-sky-300 border-b-2 border-sky-400" : "text-slate-400"}`}
        >
          Thư mục & Module
        </button>
        <button
          type="button"
          onClick={() => setMobileTab("chat")}
          className={`flex-1 py-2 ${mobileTab === "chat" ? "text-sky-300 border-b-2 border-sky-400" : "text-slate-400"}`}
        >
          Hỏi đáp AI
        </button>
        <button
          type="button"
          onClick={() => setMobileTab("code")}
          className={`flex-1 py-2 ${mobileTab === "code" ? "text-sky-300 border-b-2 border-sky-400" : "text-slate-400"}`}
        >
          Code Viewer
        </button>
      </div>

      <main className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-12">
        <div className={`${mobileTab === "explorer" ? "block" : "hidden"} lg:block lg:col-span-3 min-h-0`}>
          <ExplorerPane
            tree={tree}
            modules={modules}
            selectedPath={activeFile?.path ?? null}
            loading={explorerLoading}
            error={explorerError}
            onSelectFile={(path) => void openFile(path, null)}
          />
        </div>
        <div className={`${mobileTab === "chat" ? "block" : "hidden"} lg:block lg:col-span-5 min-h-0`}>
          <ChatPane
            messages={messages}
            sending={sending}
            onSendQuestion={handleSendQuestion}
            onOpenCitation={handleOpenCitation}
          />
        </div>
        <div className={`${mobileTab === "code" ? "block" : "hidden"} lg:block lg:col-span-4 min-h-0`}>
          <CodeViewerPane
            file={activeFile}
            highlightRange={highlightRange}
            loading={fileLoading}
            error={fileError}
          />
        </div>
      </main>
    </div>
  );
}
