from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import api_status, documents, settings as settings_router
from app.services.privacy import cleanup_expired_temp_files


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = get_settings()
    cfg.ensure_directories()
    init_db()
    if cfg.auto_delete_temp_files:
        cleanup_expired_temp_files(Path(cfg.temp_dir), cfg.temp_file_ttl_minutes)
    yield


app = FastAPI(
    title="STEMBridge API",
    description="Accessible mathematics PDF-to-HTML conversion backend with strict two-API Qwen-VL-OCR failover.",
    version="1.0.0",
    lifespan=lifespan,
)

cfg = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cfg.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(api_status.router)
app.include_router(settings_router.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "STEMBridge"}
