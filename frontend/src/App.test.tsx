import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { apiClient } from "./api/client";

describe("App baseline", () => {
  it("renders backend health status", async () => {
    vi.spyOn(apiClient, "getHealth").mockResolvedValue({
      status: "ok",
      commit_sha: null,
      ready: false,
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Trạng thái máy chủ: ok/i)).toBeInTheDocument();
    });
  });
});
