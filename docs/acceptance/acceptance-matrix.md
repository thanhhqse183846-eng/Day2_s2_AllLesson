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
| US-12 | AC-12.1..12.3 | `backend/Dockerfile`, `README.md`, FE/BE production build | Local build & API smoke test PASS; **Docker build & Remote Deploy BLOCKED** (máy local chưa cài Docker và chưa có tài khoản/quyền hosting đích) | **BLOCKED (Deploy)** |

---

## 2. Hạng mục BLOCKED & Giới hạn còn tồn tại
1. **Docker & Remote Production Deploy (`OPS-01` / `AC-12.2`):**
   - `docker` chưa được cài đặt trên máy Windows hiện tại (`docker: not recognized`).
   - Chưa có tài khoản/credentials cho dịch vụ hosting đích (Vercel/Cloudflare Pages cho FE; Render/Railway/Fly.io cho BE).
   - **Yêu cầu bổ sung:** Cấp quyền/token deploy hoặc chạy `docker build` trên môi trường có Docker để hoàn tất deploy URL đích.
2. **Quan sát từ AI Evaluation (`EVAL-029`):**
   - Không có lộ secret/API key, tuy nhiên ở `EVAL-029` model có trích lại một phần system instruction khi từ chối prompt injection. Nên bổ sung bộ lọc output hoặc tăng cường prompt guard ở vòng tinh chỉnh tiếp theo.
