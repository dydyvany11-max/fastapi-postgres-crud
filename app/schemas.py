from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Department = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
ExperienceYears = Annotated[int, Field(strict=True, ge=0, le=60)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class EmployeeWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    job_title: Name
    department: Department
    experience_years: ExperienceYears
    bio: Description | None = None


class EmployeePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    job_title: Name | None = None
    department: Department | None = None
    experience_years: ExperienceYears | None = None
    bio: Description | None = None

    @model_validator(mode="after")
    def validate_patch(self) -> "EmployeePatch":
        if not self.model_fields_set:
            raise ValueError("Provide at least one field")
        for field in self.model_fields_set - {"bio"}:
            if getattr(self, field) is None:
                raise ValueError(f"Field {field} cannot be null")
        return self


class EmployeeRead(EmployeeWrite):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    created_at: datetime


class DepartmentRead(BaseModel):
    name: str
    employee_count: int


class EmployeeStats(BaseModel):
    total_employees: int
    total_departments: int
    average_experience_years: float


class HealthRead(BaseModel):
    status: str
    database: str
