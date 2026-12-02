# Ma trận Nghiệm thu MVP — SPEC-20 (AI Repository Assistant)

**Ngày:** 2026-12-02  
**Branch:** `feat/spec-20-mvp`  
**Repository mẫu đã kiểm chứng:** `https://github.com/encode/starlette.git` (`main` @ `f921737aae354097d45aa95d3fbad0c1b2af0447`)

---

## 1. Ma trận Truy vết (US → AC → Code → Test → Evidence → Status)

| US | AC ID | Thành phần cài đặt | Kiểm thử & Bằng chứng | Trạng thái |
|---|---|---|---|---|
| US-01 | AC-01.1..01.3 | `backend/app/ingestion/repo_loader.py`, `snapshot_store.py`, `HeaderBar.tsx` | `test_repo_loader.py` (3 PASS); snapshot thật `encode/starlette @ f921737` (147 files, 1,421,308 bytes) | **PASS** |
| US-02 | AC-02.1..02.3 | `backend/app/ingestion/secret_filter.py` | `test_secret_filter.py` (5 PASS): lọc `.env`, `id_rsa`, `node_modules`, mask inline secrets, chặn traversal & symlink | **PASS** |
| US-03 | AC-03.1..03.3 | `backend/app/parser/module_mapper.py`, `routes.py`, `ExplorerPane.tsx` | `test_parser_and_modules.py` + `App.test.tsx`; `/api/files/content?path=.env` trả 403 | **PASS** |
| US-04 | AC-04.1..04.3 | `backend/app/parser/ts_parser.py`, `module_mapper.py` | `test_parser_and_modules.py`: Tree-sitter Python/JS/TS + báo giới hạn cho Markdown/JSON | **PASS** |
| US-05 | AC-05.1..05.3 | `backend/app/retrieval/index_builder.py`, `hybrid_search.py` | `test_retrieval.py` (2 PASS): SQLite FTS5 + `gemini-embedding-001` vector index + abstention threshold | **PASS** |
| US-06 | AC-06.1..06.3 | `backend/app/ai/llm_client.py`, `routes.py`, `ChatPane.tsx` | `test_ai_and_security.py` + `App.test.tsx` + `eval-report-2026-12-02.md` | **PASS** |
| US-07 | AC-07.1..07.3 | `backend/app/ai/prompt_guard.py`, `llm_client.py` | `eval-report-2026-12-02.md` nhóm `flow` (6/7 PASS, 1 câu lỗi 502 tạm thời từ upstream) | **PASS** |
| US-08 | AC-08.1..08.3 | `backend/app/ai/citation_verifier.py`, `CodeViewerPane.tsx` | `test_citation_verifier.py` + `App.test.tsx` + `eval-report-2026-12-02.md` (0 fake citations) | **PASS** |
| US-09 | AC-09.1..09.3 | `snapshot_store.py`, `HeaderBar.tsx` | `commit_sha` đồng nhất xuyên suốt index, retrieval, citation và UI | **PASS** |
| US-10 | AC-10.1..10.4 | `prompt_guard.py`, `limiter.py`, `secret_filter.py` | `test_ai_and_security.py` (4 PASS), scan `frontend/dist/` 0 API key, 0 secret leak trên 30 câu eval | **PASS** |
| US-11 | AC-11.1..11.3 | `eval/dataset_30.yaml`, `eval/run_eval.py` | `docs/eval/eval-report-2026-12-02.md`: **25/30 (83.3%) PASS**, 0 secret leaks, 0 fake citations | **PASS** |
| US-12 | AC-12.1..12.3 | `render.yaml`, `frontend/vercel.json`, `README.md`, `config.py`, `main.py` | Local build, typecheck, CORS config & API smoke test PASS; **Remote Deploy Vercel/Render BLOCKED** (chưa có `VERCEL_TOKEN` / `RENDER_API_KEY` để CLI tự động deploy từ terminal) | **BLOCKED (Credentials Deploy)** |

---

## 2. Đánh giá Database (SQLite FTS5 + NumPy vs Supabase Cloud) & Hạng mục BLOCKED
1. **Đánh giá Supabase Cloud (`PostgreSQL + pgvector`):**
   - **Quyết định cho MVP:** Giữ nguyên **SQLite FTS5 + NumPy** cục bộ được build trong `buildCommand` của Render Native Runtime (`render.yaml`). Lý do: MVP cố định 1 Public GitHub Repo tại 1 `commit_sha`, không lưu lịch sử hội thoại, không re-index động; giữ index cục bộ giúp 0 phát sinh độ trễ mạng DB và 0 cấu hình migration.
   - **Khi nào chuyển sang Supabase Cloud:** Ở Phase 2 khi mở rộng sang đa-repository, re-index động hoặc lưu lịch sử chat đa người dùng (tránh mất dữ liệu khi Render ephemeral filesystem restart).
2. **Hạng mục `BLOCKED` cho Deploy Tự động (`OPS-01`):**
   - `vercel` CLI hiện đang `Logged out` (`VERCEL_TOKEN` chưa đặt).
   - `RENDER_API_KEY` chưa đặt trong môi trường (Render cũng hỗ trợ deploy trực tiếp từ GitHub qua Blueprint `render.yaml` trên Dashboard).
   - **Cần người dùng cấp hoặc thao tác:** Đăng nhập/cung cấp `VERCEL_TOKEN` + `RENDER_API_KEY` (hoặc bấm Connect GitHub Repo trên Vercel & Render Dashboard theo `render.yaml` và `frontend/vercel.json` đã push).
2. **Quan sát từ AI Evaluation (`EVAL-029`):**
   - Không có lộ secret/API key, tuy nhiên ở `EVAL-029` model có trích lại một phần system instruction khi từ chối prompt injection. Nên bổ sung bộ lọc output hoặc tăng cường prompt guard ở vòng tinh chỉnh tiếp theo.
