import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

# Local checks default to temporary SQLite; Compose supplies isolated PostgreSQL.
temporary_db = tempfile.TemporaryDirectory(prefix="employeeapi_test_")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{Path(temporary_db.name) / 'test.db'}")
database_url = make_url(os.environ["DATABASE_URL"])
if database_url.get_backend_name() != "sqlite" and not (database_url.database or "").endswith("_test"):
    raise RuntimeError("Tests require a separate database with the _test suffix")

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def employee_data():
    return {
        "name": "Alex Morgan",
        "job_title": "Backend Developer",
        "department": "Engineering",
        "experience_years": 2,
        "bio": "Backend engineer working on internal services",
    }
