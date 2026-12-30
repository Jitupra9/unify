import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_unify.db"
os.environ["REDIS_URL"] = "redis://localhost:6399/0"  # forces clean in-memory fallback in unit tests
os.environ["UPLOAD_DIR"] = "test_uploads"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.services.seed import seed_database


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)
    if Path("test_unify.db").exists():
        Path("test_unify.db").unlink()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
