# STEMBridge

STEMBridge is a production-oriented **web application** and **AI skill** that makes mathematics education more accessible to blind and low-vision students by converting scanned and digital mathematics PDFs into mathematically meaningful, screen-reader-friendly HTML with semantic MathML — plus a spoken-first ClearSpeak/MathSpeak `SKILL.md` for Gemini, ChatGPT, Claude, and agentic tools.

> **Live AI Skill on ReadVeylo:** [STEMBridge — Spoken-First Accessible Math Assistant](https://www.readveylo.site/skills/stembridge-accessible-math)  
> **Browse All Skills:** [ReadVeylo AI Skills Directory](https://www.readveylo.site/skills)  
> **Skill Specification:** [`SKILL.md`](./SKILL.md)

## Key Features

- **10-Stage PDF-to-Accessible-HTML Pipeline**:
  1. PDF upload & security validation (magic-byte check, size/page limits, never executes embedded PDF scripts)
  2. Document inspection (digital vs. scanned page classification)
  3. Digital text extraction in reading order (PyMuPDF)
  4. Local OCR on scanned pages (optional PaddleOCR/Docling adapters, CPU-friendly fallback)
  5. Mathematical region identification
  6. Qwen-VL-OCR mathematical recognition
  7. LaTeX-to-MathML conversion (`latex2mathml`)
  8. Structural verification (balanced braces & XML MathML validation)
  9. Uncertainty detection (explicitly flags ambiguous/invalid math; preserves original extracted text and AI interpretation separately)
  10. Semantic HTML5 generation (heading hierarchy, `role="doc-pagebreak"`, `<math alttext="...">`, uncertain expression callouts)
- **Strict Two-API Qwen-VL-OCR Failover**:
  - Exactly two Qwen-VL-OCR API configurations (`API 1` and `API 2`)
  - Automatic failover on outages, timeouts, rate limits (`429`), and quota exhaustion (`402`/`403`)
  - Respects `Retry-After` headers
  - Free-quota-only mode blocks paid providers and enforces token limits
  - Job persistence and pause/resume when both APIs are unavailable
- **7 Accessible Web Pages**:
  - Home (`/`), Upload PDF (`/upload`), Processing Dashboard (`/dashboard`), Accessible Document Viewer (`/viewer`), Processing History (`/history`), API Status & Usage (`/api-status`), Settings (`/settings`)

## Quick Start (Local Development)

### 1. Environment Configuration
```bash
cp .env.example .env
# Edit .env with your QWEN_API_1_* and QWEN_API_2_* credentials
```
See [API_SETUP.md](./API_SETUP.md) for details.

### 2. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend (React + TypeScript + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Running Automated Tests
```bash
# Backend Pytest
backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# Frontend build & Playwright + axe-core E2E tests
cd frontend
npm run build
npx playwright test
```
