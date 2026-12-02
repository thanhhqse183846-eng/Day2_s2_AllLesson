# SPEC-20 — AI Repository Assistant

Trợ lý đọc hiểu repository phần mềm (MVP) với kiến trúc **React + Vite + TypeScript** (Frontend) và **FastAPI + Tree-sitter + SQLite FTS5 + Vector Index + Gemini API** (Backend).

## Giới hạn MVP đã duyệt
- Phân tích **1 Public GitHub Repository cấu hình sẵn** tại **1 `commit_sha` cố định** (mặc định `encode/starlette` @ `f921737aae354097d45aa95d3fbad0c1b2af0447`).
- Chuyên sâu **Python & JavaScript/TypeScript**; các định dạng khác chỉ đọc và báo giới hạn AST.
- Tối đa **500 file hợp lệ** và **20 MB** sau khi lọc secrets/`.env`/dependencies.
- Public Demo kèm **rate limit** theo IP ở backend; `GEMINI_API_KEY` chỉ đặt ở tầng server.

## Chạy ở Local

### 1. Backend
```bash
cd backend
cp .env.example .env
# Điền GEMINI_API_KEY vào backend/.env hoặc export biến môi trường
..\.venv\Scripts\python.exe -m app.ingestion.build_snapshot
..\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```

### 2. Frontend
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

## Kiểm thử & AI Evaluation
- Backend unit/integration/security tests & strict typecheck:
  ```bash
  cd backend
  ..\.venv\Scripts\pytest.exe -v
  ..\.venv\Scripts\mypy.exe --strict app
  ```
- Frontend typecheck, Vitest & production build:
  ```bash
  cd frontend
  npm run typecheck && npm run test && npm run build
  ```
- Chạy bộ 30 câu hỏi AI Evaluation trên hệ thống thật:
  ```bash
  .\.venv\Scripts\python.exe eval\run_eval.py
  ```

## Triển khai Production (Không dùng Docker Desktop)

### Backend — Render Native Python Runtime (`render.yaml`)
- **Root Directory:** `backend`
- **Build Command:** `pip install --upgrade pip && pip install . && python -m app.ingestion.build_snapshot`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check:** `/api/health`
- **Environment Variables:**
  - `GEMINI_API_KEY`: API key Gemini (secret trên Render)
  - `SAMPLE_REPO_URL`: `https://github.com/encode/starlette.git`
  - `SAMPLE_BRANCH`: `main`
  - `SAMPLE_COMMIT_SHA`: `f921737aae354097d45aa95d3fbad0c1b2af0447`
  - `ALLOWED_ORIGIN_REGEX`: `https://.*\.vercel\.app`

### Frontend — Vercel (`frontend/vercel.json`)
- **Root Directory:** `frontend`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Environment Variables:**
  - `VITE_API_BASE_URL`: URL dịch vụ Render Backend (ví dụ `https://spec20-ai-repo-assistant-api.onrender.com`)
