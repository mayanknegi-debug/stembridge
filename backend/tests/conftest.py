from pathlib import Path
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.database import Base


@pytest.fixture
def db_session(tmp_path: Path):
    db_file = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    upload_dir = tmp_path / "uploads"
    temp_dir = tmp_path / "temp"
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        DATABASE_URL=f"sqlite:///{tmp_path / 'test.db'}",
        QWEN_API_1_KEY="test-key-1",
        QWEN_API_1_BASE_URL="https://api1.example.test/v1",
        QWEN_API_1_MODEL="qwen-vl-ocr",
        QWEN_API_2_KEY="test-key-2",
        QWEN_API_2_BASE_URL="https://api2.example.test/v1",
        QWEN_API_2_MODEL="qwen-vl-ocr",
        AI_PRIMARY_API=1,
        AI_FAILOVER_ENABLED=True,
        FREE_QUOTA_ONLY=True,
        UPLOAD_DIR=str(upload_dir),
        TEMP_DIR=str(temp_dir),
    )
