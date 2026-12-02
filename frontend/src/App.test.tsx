import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import App from "./App";
import { apiClient } from "./api/client";

describe("Workspace 3-column flow", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "getSnapshot").mockResolvedValue({
      repo_name: "encode/starlette",
      repo_url: "https://github.com/encode/starlette.git",
      branch: "main",
      commit_sha: "f921737aae354097d45aa95d3fbad0c1b2af0447",
      indexed_at: "2026-12-02T12:00:00Z",
      file_count: 2,
      total_bytes: 100,
      supported_languages: ["python", "markdown"],
      fixed_snapshot_notice: "Phiên bản cố định",
      ready: true,
    });
    vi.spyOn(apiClient, "getTree").mockResolvedValue([
      {
        name: "starlette",
        path: "starlette",
        type: "dir",
        language: null,
        parser_supported: false,
        children: [
          {
            name: "applications.py",
            path: "starlette/applications.py",
            type: "file",
            language: "python",
            parser_supported: true,
            children: [],
          },
        ],
      },
    ]);
    vi.spyOn(apiClient, "getModules").mockResolvedValue({
      commit_sha: "f921737aae354097d45aa95d3fbad0c1b2af0447",
      modules: [
        {
          id: "README.md",
          name: "README",
          path: "README.md",
          language: "markdown",
          symbols: [],
          parser_supported: false,
          limitation_note: "Ngôn ngữ 'markdown' chưa hỗ trợ phân tích AST/symbol trong MVP.",
        },
      ],
      edges: [],
    });
  });

  it("loads snapshot, sends question, and opens citation in CodeViewer", async () => {
    vi.spyOn(apiClient, "askQuestion").mockResolvedValue({
      answer: "Class Starlette nằm trong starlette/applications.py.",
      citations: [
        {
          file_path: "starlette/applications.py",
          start_line: 1,
          end_line: 2,
          commit_sha: "f921737aae354097d45aa95d3fbad0c1b2af0447",
          snippet: "class Starlette:",
        },
      ],
      commit_sha: "f921737aae354097d45aa95d3fbad0c1b2af0447",
      abstained: false,
      retrieval_count: 1,
    });

    vi.spyOn(apiClient, "getFileContent").mockResolvedValue({
      path: "starlette/applications.py",
      commit_sha: "f921737aae354097d45aa95d3fbad0c1b2af0447",
      language: "python",
      parser_supported: true,
      total_lines: 2,
      lines: ["class Starlette:", "    pass"],
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("encode/starlette")).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/Đặt câu hỏi/i);
    fireEvent.change(input, { target: { value: "Class Starlette ở đâu?" } });
    fireEvent.click(screen.getByRole("button", { name: /Gửi/i }));

    const citBtn = await screen.findByRole("button", {
      name: /starlette\/applications\.py:1-2/i,
    });
    fireEvent.click(citBtn);

    await waitFor(() => {
      expect(screen.getByText("class Starlette:")).toBeInTheDocument();
    });
  });

  it("displays real error when AI API fails", async () => {
    vi.spyOn(apiClient, "askQuestion").mockRejectedValue(new Error("Gemini API timeout."));

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText("encode/starlette")).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/Đặt câu hỏi/i);
    fireEvent.change(input, { target: { value: "Test timeout" } });
    fireEvent.click(screen.getByRole("button", { name: /Gửi/i }));

    await waitFor(() => {
      expect(screen.getByText("Gemini API timeout.")).toBeInTheDocument();
    });
  });
});
