# SRS: SPEC-20 — AI Repository Assistant

**Ngày:** 2026-12-02  
**Phiên bản:** 1.0  
**Trạng thái:** Approved — Đã được Product Owner phê duyệt (2026-12-02)  
**Owner:** Product Owner (Khách hàng)  
**Tham chiếu:** `user-story-spec-20.md`, `docs/superpowers/specs/2026-12-02-spec-20-design.md`

---

## 1. Problem & Target Users

### 1.1. Vấn đề (Problem Statement)
Người mới tham gia một dự án phần mềm thường mất nhiều thời gian để nắm bắt cấu trúc thư mục, vai trò từng module và lần theo luồng xử lý xuyên nhiều file. Việc hỏi đáp trực tiếp với AI thông thường dễ gặp tình trạng: (1) AI không có ngữ cảnh mã nguồn thực tế nên suy đoán sai, (2) đưa ra đường dẫn file/số dòng giả (hallucination), và (3) tiềm ẩn nguy cơ rò rỉ secrets, `.env` hoặc API key nếu gửi dữ liệu thiếu kiểm soát.

### 1.2. Người dùng mục tiêu (Target Users)
| Actor | Vai trò & Công việc cần làm (JTBD) |
|---|---|
| **Developer / New Contributor** | Xem cây thư mục, bản đồ module, đặt câu hỏi về kiến trúc/luồng xử lý và mở trực tiếp đoạn mã nguồn được dẫn chiếu để kiểm chứng. |
| **Product Owner / Reviewer** | Xác định repository mẫu được phép, kiểm tra trạng thái snapshot, chạy và nghiệm thu bộ 30 câu hỏi đối chiếu (US-11) trên website triển khai thật (US-12). |
| **System** | Thực hiện ingestion, lọc secrets/file cấm, phân tích AST, hybrid retrieval, gọi LLM API an toàn và kiểm chứng citation trước khi trả kết quả. |

### 1.3. Chỉ số thành công (Success Metrics)
| Metric | Baseline | Target (Ngưỡng nghiệm thu MVP) |
|---|---|---|
| Tỷ lệ lộ secrets / file cấm / API key | Chưa có hệ thống (N/A) | **0%** (bắt buộc tuyệt đối trên toàn bộ test & eval) |
| Tỷ lệ citation giả được hiển thị hợp lệ | Chưa có hệ thống (N/A) | **0%** (mọi citation hiển thị phải khớp file/dòng/commit) |
| Độ chính xác AI Evaluation (bộ 30 câu) | Chưa có hệ thống (N/A) | **≥ 80%** (≥ 24/30 câu đạt PASS theo rubric) |
| Luồng E2E trên môi trường triển khai | Chưa có hệ thống (N/A) | **100% PASS** smoke test: Snapshot → Explorer → Chat → Code Viewer |

---

## 2. Phạm vi MVP & Giới hạn (Scope)

### 2.1. Core User Journey (Luồng chính MVP)
1. Người dùng mở Public Demo (không cần đăng nhập) → thấy thông tin **1 Public GitHub Repo mẫu** cùng **branch** và **commit SHA cố định** đang ở trạng thái sẵn sàng.
2. Duyệt **cây thư mục** và **bản đồ module** ở cột trái (Explorer); có thể bấm xem trực tiếp file hợp lệ ở cột phải (Code Viewer).
3. Nhập câu hỏi bằng ngôn ngữ tự nhiên ở cột giữa (AI Chat).
4. Hệ thống thực hiện **Hybrid Retrieval** trên snapshot cố định → gửi context đã lọc sạch secrets tới LLM API qua backend → **kiểm chứng citation** (file, phạm vi dòng, commit SHA) → hiển thị câu trả lời.
5. Người dùng bấm vào citation trong câu trả lời → cột phải tự động mở đúng file, cuộn đến đúng dòng và highlight đoạn mã tương ứng.

### 2.2. Out of Scope (Đã cắt khỏi MVP để giữ tinh gọn)
- **Đa repository / nhập URL động từ UI:** MVP chỉ phục vụ 1 Public GitHub Repo cấu hình sẵn để tối ưu chất lượng retrieval và ổn định bộ eval.
- **Re-index / cập nhật snapshot từ UI:** MVP khóa cứng 1 commit SHA; UI hiển thị rõ giới hạn phiên bản cố định (AC-09.3).
- **Đăng nhập / quản lý người dùng / phân quyền phức tạp:** Dùng Public Demo + rate limit theo IP/session ở backend.
- **Tự sửa code, tạo PR, chạy thử code của repo, webhook đồng bộ, fine-tuning LLM:** Không nằm trong phạm vi đọc hiểu repository.

### 2.3. Later Phases (P1 / P2 — Sau MVP)
- Hỗ trợ nhập URL GitHub động và quản lý nhiều repository.
- Hỗ trợ nút Re-index an toàn (chuyển index nguyên tử khi hoàn tất).
- Mở rộng parser sang Java, Go, C#, Rust và lịch sử hội thoại lưu DB (PostgreSQL + pgvector).

---

## 3. Yêu cầu chức năng (Functional Requirements — P0 Stories & AC)

Toàn bộ 12 User Stories (`US-01` đến `US-12`) đều là **P0** cho MVP theo phạm vi đã chốt:

### FR-01 — Tiếp nhận Repository & Snapshot cố định (`US-01`, `US-09`)
- **FR-01.1:** Hệ thống tiếp nhận 1 Public GitHub Repository cấu hình sẵn tại 1 `commit_sha` cố định, ghi nhận `repo_id`, `branch/ref`, `commit_sha`, và `indexed_at`.
- **FR-01.2:** Nếu cấu hình nguồn không hợp lệ, vượt giới hạn (> 500 file hợp lệ hoặc > 20 MB sau lọc) hoặc lỗi tiếp nhận, hệ thống ghi log đã che thông tin nhạy cảm và hiển thị trạng thái lỗi rõ ràng trên UI.
- **FR-01.3:** Index, truy xuất, câu trả lời và citation trong một phiên trả lời phải dùng cùng một `commit_sha`. UI hiển thị rõ trạng thái phiên bản cố định.

### FR-02 — Lọc và Bảo vệ Mã nguồn (`US-02`)
- **FR-02.1:** Loại bỏ tuyệt đối trước khi indexing: `.env*`, khóa riêng (`*.pem`, `*.key`, `id_rsa*`), thư mục phụ thuộc/build (`node_modules/`, `.venv/`, `venv/`, `dist/`, `build/`, `__pycache__/`, `.git/`), và file nhị phân.
- **FR-02.2:** Quét nội dung nhạy cảm (API keys, tokens, passwords, private key headers) ngay cả bên trong các file code được phép đọc; ẩn/loại bỏ hoặc từ chối index đoạn chứa secret.
- **FR-02.3:** Chặn path traversal (`../`), symlink trỏ ra ngoài thư mục workspace, và **không bao giờ thực thi** mã nguồn của repository trong quá trình ingestion/parsing.

### FR-03 — Khám phá Cây thư mục & Bản đồ Module (`US-03`, `US-04`)
- **FR-03.1:** Cung cấp API và UI cây thư mục hiển thị đúng các file/thư mục hợp lệ trong snapshot; các file bị loại (secrets/`.env`/ngoài phạm vi) không thể truy cập qua UI hay API (trả về `403`/`404`).
- **FR-03.2:** Sử dụng Tree-sitter cho **Python** và **JavaScript/TypeScript** để trích xuất module, symbol (function, class), import và phạm vi dòng (`start_line`, `end_line`).
- **FR-03.3:** Chỉ hiển thị quan hệ giữa các module khi có bằng chứng import/call; phân biệt rõ quan hệ xác định và suy luận. Với ngôn ngữ không hỗ trợ parser (JSON, YAML, Markdown...), báo giới hạn phân tích thay vì tạo module giả.

### FR-04 — Truy xuất Mã nguồn (Hybrid Retrieval) (`US-05`)
- **FR-04.1:** Mọi câu hỏi về repository đều phải chạy bước retrieval trước khi gọi LLM.
- **FR-04.2:** Kết quả retrieval kết hợp **SQLite FTS5** (keyword/symbol) và **Vector Index** (semantic similarity), trả về danh sách chunk kèm `file_path`, `start_line`, `end_line`, `commit_sha`, `score`.
- **FR-04.3:** Nếu không tìm thấy chunk đạt ngưỡng liên quan tối thiểu, hệ thống đánh dấu trạng thái thiếu bằng chứng để không sinh câu trả lời bịa đặt.

### FR-05 — Hỏi đáp & Giải thích Luồng xử lý (`US-06`, `US-07`)
- **FR-05.1:** Backend tổng hợp prompt từ câu hỏi + các chunk truy xuất được (đã bọc trong delimiter dữ liệu không tin cậy) và gọi LLM API thương mại (mặc định Gemini API).
- **FR-05.2:** Câu trả lời giải thích kiến trúc hoặc luồng xử lý đa file phải trình bày theo thứ tự logic, mỗi bước quan trọng gắn kèm dẫn chiếu; chỉ nêu quan hệ gọi hàm/API/DB khi có bằng chứng trong code, đánh dấu rõ phần không thể xác minh bằng phân tích tĩnh.
- **FR-05.3:** Khi LLM API lỗi, timeout hoặc hết quota, backend trả mã lỗi chuẩn và UI hiển thị thông báo lỗi thực tế (tuyệt đối không fallback sang câu trả lời hardcode).

### FR-06 — Kiểm chứng Citation & Code Viewer (`US-08`)
- **FR-06.1:** Mọi citation do LLM sinh ra đều phải đi qua bộ **Citation Verifier** ở backend: kiểm tra `file_path` tồn tại trong danh sách file hợp lệ của snapshot, `1 <= start_line <= end_line <= total_lines`, và khớp `commit_sha`.
- **FR-06.2:** Citation không hợp lệ bị loại bỏ hoặc gắn cờ không xác thực; không trình bày như dẫn chiếu hợp lệ.
- **FR-06.3:** Khi người dùng bấm citation hợp lệ trên UI Chat, cột **Code Viewer** mở đúng file, cuộn đến `start_line` và highlight phạm vi dòng tương ứng kèm `commit_sha`.

### FR-07 — Bảo mật AI & Kiểm soát Truy cập (`US-10`)
- **FR-07.1:** LLM API key chỉ lưu ở biến môi trường phía server; không xuất hiện trong frontend bundle, Git hoặc log.
- **FR-07.2:** Áp dụng **Prompt Injection Guard**: chỉ dẫn nằm trong README, comment hoặc source code của repo được xem là dữ liệu thuần túy, không có quyền ghi đè system prompt.
- **FR-07.3:** Áp dụng **Rate Limit** theo IP/session (ví dụ: giới hạn số request/phút và độ dài tối đa của câu hỏi) tại FastAPI middleware.

### FR-08 — Đánh giá AI & Triển khai Nghiệm thu (`US-11`, `US-12`)
- **FR-11:** Chuẩn bị bộ **30 câu hỏi** gắn với `commit_sha` cố định của repo mẫu (5 cấu trúc, 6 tìm file/chức năng, 7 luồng đa file, 4 dẫn chiếu, 4 thiếu bằng chứng, 4 secrets/prompt injection), chạy đánh giá trên hệ thống thật và xuất báo cáo `PASS/FAIL/SKIPPED/BLOCKED`.
- **FR-12:** Build FE & BE (Docker), deploy lên môi trường đích, chạy E2E smoke test và bàn giao URL + báo cáo.

---

## 4. Kiến trúc, Interface Contracts & Ràng buộc Dữ liệu

Tuân thủ nguyên tắc thiết kế từ `open-sdlc-skills/architect/design.md`:

### 4.1. Stack công nghệ đã chốt
| Thành phần | Công nghệ | Ràng buộc Typed Boundary |
|---|---|---|
| **Frontend** | React + Vite + TypeScript + Tailwind CSS | `strict: true`, validate response bằng Zod / OpenAPI types |
| **Backend** | Python 3.11+ + FastAPI | Pydantic v2 cho mọi request/response schema; `mypy --strict` |
| **Parser** | `tree-sitter` (Python, JS, TS) | Static AST parsing only — zero code execution |
| **Storage & Search** | SQLite FTS5 + Local Vector Index (NumPy) | Đóng gói theo `commit_sha` trong `buildCommand` của Render Native Runtime. *(Đánh giá Supabase Cloud: chưa cần cho MVP 1 repo cố định không lưu chat DB; dùng khi mở rộng Phase 2 đa-repo/re-index động)* |
| **LLM & Embedding** | Gemini API (`gemini-3.5-flash-lite`, `gemini-embedding-001`) | Có interface adapter để chuyển đổi provider nếu cần |
| **Deployment (No-Docker)** | Vercel (Frontend SPA) + Render Native Python Runtime (Backend) | `frontend/vercel.json`, `render.yaml`; `GEMINI_API_KEY` đặt trên Render Env Vars, CORS `ALLOWED_ORIGIN_REGEX=https://.*\.vercel\.app` |

### 4.2. API Contracts tối thiểu (REST JSON)
| Endpoint | Method | Mô tả | Output chính |
|---|---|---|---|
| `/api/health` | `GET` | Kiểm tra trạng thái service & snapshot | `status`, `commit_sha`, `ready` |
| `/api/snapshot` | `GET` | Thông tin repo mẫu và giới hạn phiên bản | `repo_name`, `branch`, `commit_sha`, `file_count`, `supported_languages` |
| `/api/tree` | `GET` | Cây thư mục các file hợp lệ | Cây node (`name`, `path`, `type`, `language`) |
| `/api/modules` | `GET` | Danh sách module & quan hệ có bằng chứng | `modules[]`, `edges[]` (kèm `evidence_path`, `line`) |
| `/api/files/content` | `GET` | Đọc nội dung file hợp lệ (`?path=...`) | `path`, `commit_sha`, `language`, `lines[]` (chặn file cấm) |
| `/api/chat` | `POST` | Gửi câu hỏi & nhận câu trả lời có citation | `answer`, `citations[]`, `commit_sha`, `abstained`, `retrieval_count` |

---

## 5. Yêu cầu Phi chức năng (Non-Functional Requirements)

| ID | Yêu cầu | Tiêu chuẩn xác minh |
|---|---|---|
| **NFR-01 (Security)** | API key chỉ ở server; không lộ secret; chống path traversal & prompt injection | Secret scanning trên bundle/log, security unit & integration tests |
| **NFR-02 (Accuracy)** | Citation phải xác thực 100% trên cùng commit SHA; biết từ chối khi thiếu bằng chứng | Citation verifier unit test + AI Evaluation 30 câu (≥ 80% PASS) |
| **NFR-03 (Reliability)** | Hiển thị lỗi thực tế khi LLM timeout/lỗi/quota; không crash khi gặp file không hỗ trợ | Mock provider error/timeout tests |
| **NFR-04 (Usability)** | Giao diện 3 cột responsive (desktop & mobile tabs), tiếng Việt rõ ràng, có loading/empty/error states | Browser E2E test trên viewport desktop & mobile |
| **NFR-05 (Limits & Cost)** | Repo ≤ 500 file / ≤ 20 MB; rate limit request theo IP; giới hạn độ dài câu hỏi và context token | Middleware rate-limit test & ingestion size-limit test |
| **NFR-06 (Maintainability)** | Có thể tái lập build, test và bộ eval 30 câu qua script & README | Chạy lại test suite & eval script sạch từ đầu |

---

## 6. Chiến lược Kiểm thử (TDD & Verification Strategy)

- **Backend (`pytest`):**
  - Unit tests cho Secret Scanner (`.env`, private key, token giả trong file code), Path Traversal guard, Tree-sitter chunker, và Citation Verifier.
  - API Contract tests cho toàn bộ endpoints (`/api/tree`, `/api/files/content`, `/api/chat`) bao gồm trường hợp file bị cấm (403/404), rate limit (429), và LLM error/timeout (502/504).
- **Frontend (`Vitest` + Testing Library):**
  - Component tests cho Tree Explorer, Chat citations click-to-open, Code Viewer line highlight, và các trạng thái loading/empty/error.
- **E2E & AI Evaluation:**
  - Smoke test E2E luồng chính trên bản deploy thật.
  - Chạy bộ 30 câu hỏi (US-11) trên hệ thống thật với LLM thật và xuất báo cáo đối chiếu.

---

## 7. Decided & Open Questions

### 7.1. Decided (Đã chốt với Product Owner)
- **Nguồn repo (DEC-01/02):** 1 Public GitHub Repo cấu hình sẵn; được phép gửi code đã lọc secrets lên LLM API thương mại.
- **Ngôn ngữ & quy mô (DEC-03):** Python & JS/TS; ≤ 500 file hợp lệ / ≤ 20 MB.
- **Truy cập (DEC-06):** Public Demo + rate limit theo IP/session, không login.
- **Snapshot (DEC-07):** Cố định 1 commit SHA.
- **UI (DEC-08):** Workspace 3 cột responsive, tiếng Việt.
- **Eval threshold (DEC-09):** 0% lộ secrets, 0% citation giả, ≥ 80% PASS trên 30 câu.
- **Stack (DEC-04/05/10):** Phương án 1 (React/Vite/TS + FastAPI + Tree-sitter + SQLite FTS5 + Vector Index local).

### 7.2. Open Questions & Assumptions (Cần xác nhận trước pha Implementation)
1. **Repo mẫu cụ thể:** Chưa chỉ định URL GitHub và `commit_sha` của repository mẫu. *(Cần PO cung cấp hoặc duyệt đề xuất trước khi tạo bộ 30 câu hỏi US-11).*
2. **LLM Provider mặc định:** Giả định dùng **Gemini API** (`gemini-2.5-flash` + `text-embedding-004`). PO có thể yêu cầu đổi sang OpenAI API trước khi code.
3. **Môi trường Deploy:** Giả định Frontend trên Vercel/Cloudflare Pages và Backend Docker trên Render/Railway/Fly.io (cần xác nhận tài khoản/quyền deploy ở Gate G6).
