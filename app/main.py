from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_session
from app.models import Employee
from app.schemas import EmployeePatch, EmployeeRead, EmployeeWrite


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create missing tables; use migrations for changes to existing schemas.
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="Employee Directory API",
    description="REST API for managing an employee directory with PostgreSQL persistence.",
    version="1.0.0",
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
