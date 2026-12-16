from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Response, status
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import Base, engine, get_session
from app.models import Employee
from app.schemas import (
    DepartmentRead, EmployeePatch, EmployeeRead, EmployeeStats, EmployeeWrite, HealthRead,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create missing tables; use migrations for changes to existing schemas.
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="Employee Directory API",
    description="REST API for managing an employee directory with PostgreSQL persistence.",
    version="1.1.0",
    lifespan=lifespan,
)
DbSession = Annotated[Session, Depends(get_session)]
EmployeeId = Annotated[int, Path(gt=0)]


def find_employee(employee_id: int, session: Session) -> Employee:
    employee = session.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@app.post("/employees", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED, tags=["Employees"])
def create_employee(payload: EmployeeWrite, session: DbSession, response: Response):
    employee = Employee(**payload.model_dump())
    session.add(employee)
    session.commit()
    session.refresh(employee)
    response.headers["Location"] = f"/employees/{employee.id}"
    return employee


@app.get("/employees", response_model=list[EmployeeRead], tags=["Employees"])
def list_employees(
    session: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return session.scalars(select(Employee).order_by(Employee.id).offset(offset).limit(limit)).all()


@app.get("/employees/search", response_model=list[EmployeeRead], tags=["Employees"])
def search_employees(
    session: DbSession,
    q: Annotated[str, Query(min_length=1, max_length=100)],
    department: Annotated[str | None, Query(min_length=1, max_length=150)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    term = q.strip()
    if not term:
        raise HTTPException(status_code=422, detail="Search query must not be blank")
    statement = select(Employee).where(or_(
        Employee.name.icontains(term, autoescape=True),
        Employee.job_title.icontains(term, autoescape=True),
    ))
    if department is not None:
        statement = statement.where(Employee.department == department)
    return session.scalars(statement.order_by(Employee.id).offset(offset).limit(limit)).all()


@app.get("/departments", response_model=list[DepartmentRead], tags=["Directory"])
def list_departments(session: DbSession):
    rows = session.execute(select(
        Employee.department, func.count(Employee.id),
    ).group_by(Employee.department).order_by(Employee.department)).all()
    return [{"name": name, "employee_count": count} for name, count in rows]


@app.get("/statistics", response_model=EmployeeStats, tags=["Directory"])
def get_statistics(session: DbSession):
    total, departments, average = session.execute(select(
        func.count(Employee.id), func.count(func.distinct(Employee.department)),
        func.avg(Employee.experience_years),
    )).one()
    return {
        "total_employees": total,
        "total_departments": departments,
        "average_experience_years": round(float(average or 0), 2),
    }


@app.get("/health", response_model=HealthRead, tags=["Operations"])
def health(session: DbSession):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ok", "database": "connected"}


@app.get("/employees/{employee_id}", response_model=EmployeeRead, tags=["Employees"])
def get_employee(employee_id: EmployeeId, session: DbSession):
    return find_employee(employee_id, session)


@app.put("/employees/{employee_id}", response_model=EmployeeRead, tags=["Employees"])
def replace_employee(employee_id: EmployeeId, payload: EmployeeWrite, session: DbSession):
    employee = find_employee(employee_id, session)
    for field, value in payload.model_dump().items():
        setattr(employee, field, value)
    session.commit()
    session.refresh(employee)
    return employee


@app.patch("/employees/{employee_id}", response_model=EmployeeRead, tags=["Employees"])
def update_employee(employee_id: EmployeeId, payload: EmployeePatch, session: DbSession):
    employee = find_employee(employee_id, session)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(employee, field, value)
    session.commit()
    session.refresh(employee)
    return employee


@app.delete("/employees/{employee_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Employees"])
def delete_employee(employee_id: EmployeeId, session: DbSession) -> Response:
    employee = find_employee(employee_id, session)
    session.delete(employee)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
