from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError

from app.main import find_employee, health
from app.models import Employee

pytestmark = pytest.mark.unit


def test_lookup_returns_existing_employee():
    employee = Employee(id=7, name="Alex", job_title="Developer", department="Engineering", experience_years=2)
    session = Mock(spec=Session)
    session.get.return_value = employee
    assert find_employee(7, session) is employee
    session.get.assert_called_once_with(Employee, 7)


def test_lookup_translates_missing_employee_to_http_404():
    session = Mock(spec=Session)
    session.get.return_value = None
    with pytest.raises(HTTPException) as error:
        find_employee(7, session)
    assert error.value.status_code == 404
    assert error.value.detail == "Employee not found"


def test_health_returns_503_when_database_fails():
    session = Mock(spec=Session)
    session.execute.side_effect = OperationalError("SELECT 1", {}, Exception("connection lost"))
    with pytest.raises(HTTPException) as error:
        health(session)
    assert error.value.status_code == 503
    assert error.value.detail == "Database unavailable"
