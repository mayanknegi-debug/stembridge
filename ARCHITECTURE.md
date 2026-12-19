# STEMBridge Architecture

## High-Level System Design

STEMBridge is a decoupled web application with a **React + TypeScript + Tailwind CSS** frontend and a **FastAPI + Pydantic + SQLAlchemy** backend.

```
[React/TS Frontend (Vite)]  <-- /api/* (JSON / HTML) -->  [FastAPI Backend]
                                                              |
      +-------------------------------------------------------+
      |                                                       |
[SQLAlchemy ORM]                                    [10-Stage PDF Pipeline]
(SQLite dev / PostgreSQL prod)                      1. Upload & Validation (PyMuPDF)
                                                    2. Document Inspection
                                                    3. Digital Text Extraction & PNG Render
                                                    4. Local OCR (optional PaddleOCR/Docling)
                                                    5. Math Region Detection
                                                    6. Qwen-VL-OCR (API 1 -> Failover API 2)
                                                    7. LaTeX -> MathML (latex2mathml)
                                                    8. Structural Verification
                                                    9. Uncertainty Detection
                                                   10. Accessible HTML5 Output
```

## Database Portability

- Development uses **SQLite** (`sqlite:///./backend/data/stembridge.db`).
- Models in `backend/app/models.py` use standard SQLAlchemy 2.0 portable types (`String`, `Integer`, `Boolean`, `Text`, `DateTime`, `Float`, `JSON`) so production deployments can switch `DATABASE_URL` to **PostgreSQL** (`postgresql+psycopg://...`) without schema rewrites.

## Privacy & Security Boundaries

- API credentials (`QWEN_API_1_KEY`, `QWEN_API_2_KEY`) are loaded only in `backend/app/config.py` and never serialized in API responses.
- Uploaded PDFs are validated for `%PDF-` signature, size, and page limits; embedded PDF JavaScript/actions are detected for warning purposes and **never executed**.
- Temporary rendered page PNGs are stored per job under `TEMP_DIR` and deleted automatically upon completion when `AUTO_DELETE_TEMP_FILES=true` (or after `TEMP_FILE_TTL_MINUTES`).
