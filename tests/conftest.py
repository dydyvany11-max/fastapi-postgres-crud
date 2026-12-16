import os
import tempfile
from pathlib import Path

import pytest
import allure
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


@pytest.fixture(autouse=True)
def report_labels(request):
    allure.dynamic.epic("Employee Directory API")
    is_unit = "unit" in request.node.path.parts
    allure.dynamic.feature("Unit tests" if is_unit else "API integration tests")
    allure.dynamic.suite(request.node.path.stem.removeprefix("test_"))


def attach_http_exchange(response):
    response.read()
    with allure.step(f"{response.request.method} {response.request.url.path} -> {response.status_code}"):
        if response.request.content:
            allure.attach(response.request.content.decode(), "Request body", allure.attachment_type.JSON)
        allure.attach(response.text or "<empty>", "Response body", allure.attachment_type.TEXT)


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    try:
        with TestClient(app) as test_client:
            test_client.event_hooks["response"].append(attach_http_exchange)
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
