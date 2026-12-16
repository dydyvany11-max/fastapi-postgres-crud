import allure
import pytest
from pydantic import ValidationError

from app.schemas import EmployeePatch, EmployeeWrite

pytestmark = pytest.mark.unit

VALID = {
    "name": "Alex Morgan", "job_title": "Developer", "department": "Engineering",
    "experience_years": 2, "bio": "Builds APIs",
}


@allure.title("Write model trims surrounding whitespace")
def test_write_trims_text():
    model = EmployeeWrite(**{**VALID, "name": " Alex ", "department": " Engineering ", "bio": " APIs "})
    assert (model.name, model.department, model.bio) == ("Alex", "Engineering", "APIs")


@pytest.mark.parametrize("years", [0, 60])
def test_experience_boundaries(years):
    assert EmployeeWrite(**{**VALID, "experience_years": years}).experience_years == years


@pytest.mark.parametrize("years", [-1, 61, True, 2.5, "2", None])
def test_experience_rejects_invalid_values(years):
    with pytest.raises(ValidationError):
        EmployeeWrite(**{**VALID, "experience_years": years})


@pytest.mark.parametrize("field,value", [
    ("name", " "), ("name", "a" * 101), ("job_title", ""),
    ("job_title", "a" * 101), ("department", " "), ("department", "a" * 151),
    ("bio", "a" * 2001),
])
def test_text_constraints(field, value):
    with pytest.raises(ValidationError):
        EmployeeWrite(**{**VALID, field: value})


@pytest.mark.parametrize("field", ["name", "job_title", "department", "experience_years"])
def test_write_requires_all_mandatory_fields(field):
    payload = {key: value for key, value in VALID.items() if key != field}
    with pytest.raises(ValidationError):
        EmployeeWrite(**payload)


@pytest.mark.parametrize("model", [EmployeeWrite, EmployeePatch])
def test_unknown_fields_are_rejected(model):
    with pytest.raises(ValidationError):
        model(**{**VALID, "unexpected": "value"})


@allure.title("PATCH dumps only supplied fields, including explicit null bio")
def test_patch_preserves_field_presence():
    assert EmployeePatch(experience_years=0).model_dump(exclude_unset=True) == {"experience_years": 0}
    assert EmployeePatch(bio=None).model_dump(exclude_unset=True) == {"bio": None}


@pytest.mark.parametrize("field", ["name", "job_title", "department", "experience_years"])
def test_patch_rejects_null_mandatory_fields(field):
    with pytest.raises(ValidationError):
        EmployeePatch(**{field: None})


def test_empty_patch_is_rejected():
    with pytest.raises(ValidationError):
        EmployeePatch()


def test_write_defaults_bio_to_null():
    assert EmployeeWrite(**{k: v for k, v in VALID.items() if k != "bio"}).bio is None
