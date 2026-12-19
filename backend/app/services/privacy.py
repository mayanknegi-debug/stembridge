import shutil
import time
from pathlib import Path
from sqlalchemy.orm import Session

from app.models import DocumentJob


def cleanup_job_temp_files(temp_dir: Path, job_id: str, db: Session | None = None) -> bool:
    """Delete temporary rendered page images for a completed job."""
    job_temp = temp_dir / job_id
    removed = False
    if job_temp.exists() and job_temp.is_dir():
        shutil.rmtree(job_temp, ignore_errors=True)
        removed = True
    if db is not None:
        job = db.get(DocumentJob, job_id)
        if job is not None:
            job.temp_cleaned = True
            db.commit()
    return removed


def cleanup_expired_temp_files(temp_dir: Path, ttl_minutes: int) -> int:
    """Remove temporary job directories older than ttl_minutes."""
    if not temp_dir.exists():
        return 0
    cutoff = time.time() - (ttl_minutes * 60)
    cleaned_count = 0
    for child in temp_dir.iterdir():
        if child.is_dir():
            try:
                if child.stat().st_mtime < cutoff:
                    shutil.rmtree(child, ignore_errors=True)
                    cleaned_count += 1
            except OSError:
                continue
    return cleaned_count
