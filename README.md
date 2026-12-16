# FastAPI PostgreSQL CRUD

[![CI](https://github.com/dydyvany11-max/fastapi-postgres-crud/actions/workflows/ci.yml/badge.svg)](https://github.com/dydyvany11-max/fastapi-postgres-crud/actions/workflows/ci.yml)

A containerized REST API for managing an employee directory, built with **Python 3.12,
FastAPI, SQLAlchemy 2, Pydantic 2 and PostgreSQL 17**.

This backend portfolio project demonstrates request validation, persistent storage,
PUT/PATCH semantics, paginated reads and automated tests against an isolated PostgreSQL database.

## Public deployment on Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/dydyvany11-max/fastapi-postgres-crud)

The included `render.yaml` provisions a Free Docker web service and a Free PostgreSQL
database in Frankfurt, connects them over the internal network, and uses `/health`
for readiness. Sign in to Render, click the button, and confirm the Blueprint deployment.
Once the service is Live, open its assigned HTTPS URL followed by `/docs` and share that
Swagger link with your tester. No local Docker installation is needed for hosted testing.

Render supplies `DATABASE_URL` automatically; standard PostgreSQL URLs are converted to
the SQLAlchemy psycopg driver. The container listens on Render's `PORT` environment variable.
Use only sample employee data in this public demo: its CRUD operations are unauthenticated.

Free Render PostgreSQL databases expire after 30 days. Free web services sleep after
15 idle minutes and can take around a minute to wake up on the next request.
See [Render's free-tier limits](https://render.com/docs/free).

## Quick start

Requires Docker with Compose (Linux containers on Windows).

```sh
git clone https://github.com/dydyvany11-max/fastapi-postgres-crud.git
cd fastapi-postgres-crud
docker compose up --build -d --wait
```

- [Swagger UI](http://localhost:8000/docs)
- [ReDoc](http://localhost:8000/redoc)
- [OpenAPI](http://localhost:8000/openapi.json)

The database starts empty; missing tables are created on startup. PostgreSQL is accessible
only within the Compose network. A named volume preserves data across container restarts.
The API runs as a non-root user and binds to localhost.

## API

| Method | Endpoint | Behavior | Success |
| --- | --- | --- | --- |
| POST | `/employees` | Create an employee | 201, JSON and Location header |
| GET | `/employees?offset=0&limit=20` | List employees ordered by ID | 200, JSON array |
| GET | `/employees/{id}` | Fetch one employee | 200, JSON |
| PUT | `/employees/{id}` | Replace editable fields | 200, JSON |
| PATCH | `/employees/{id}` | Update supplied fields | 200, JSON |
| DELETE | `/employees/{id}` | Delete an employee | 204, empty body |
| GET | `/employees/search?q=alex&department=Engineering` | Search name or job title, optionally filter by department | 200, JSON array |
| GET | `/departments` | List departments with employee counts | 200, JSON array |
| GET | `/statistics` | Employee count, department count and average experience | 200, JSON |
| GET | `/health` | Check API and database connectivity | 200, JSON; 503 if database unavailable |

There are **10 API operations**, excluding generated Swagger, ReDoc and OpenAPI routes.
Search is case-insensitive, treats `%` and `_` as literal characters, and supports
the same `offset` and `limit` pagination as the employee list. Department filtering is exact.
Statistics return zero counts and an average of `0.0` for an empty directory.

Example POST request:

```json
{
  "name": "Alex Morgan",
  "job_title": "Backend Developer",
  "department": "Engineering",
  "experience_years": 3,
  "bio": "Develops internal APIs and backend services."
}
```

The response also includes a generated `id` and `created_at` timestamp.
Use **Try it out** in Swagger to exercise the complete CRUD flow.

### Validation and update semantics

- `name` and `job_title`: required, 1–100 characters after trimming whitespace.
- `department`: required, 1–150 characters after trimming whitespace.
- `experience_years`: required, a strict integer from 0 to 60.
- `bio`: optional, nullable, up to 2,000 characters; defaults to `null`.
- Pagination: `offset >= 0`, `1 <= limit <= 100`.
- Invalid bodies, invalid IDs and unknown fields return **422**.
- Missing employees return **404**, including PUT to nonexistent IDs.
- PUT requires all required fields. Omitting `bio` resets it to `null`.
- PATCH preserves omitted fields. `{"bio": null}` clears the biography.
- Empty PATCH requests and `null` for required fields return **422**.

### Example with curl

```sh
curl -X POST http://localhost:8000/employees \
  -H 'Content-Type: application/json' \
  -d '{"name":"Alex Morgan","job_title":"Backend Developer","department":"Engineering","experience_years":3}'

curl http://localhost:8000/employees
curl http://localhost:8000/employees/1

curl -X PATCH http://localhost:8000/employees/1 \
  -H 'Content-Type: application/json' -d '{"experience_years":4}'

curl -X PUT http://localhost:8000/employees/1 \
  -H 'Content-Type: application/json' \
  -d '{"name":"Alex Morgan","job_title":"Senior Developer","department":"Engineering","experience_years":4}'

curl -i -X DELETE http://localhost:8000/employees/1
```

Replace `1` with the ID returned by POST. In PowerShell, use `curl.exe` or Swagger
if `curl` resolves to a PowerShell alias.

## Architecture

```text
HTTP client → FastAPI routes → SQLAlchemy session → PostgreSQL
                   ↕
           Pydantic schemas
```

Routes coordinate HTTP behavior and persistence. Schemas validate input and define the
response contract. Models define the relational schema, including a database check on
experience years. Each request gets a separate SQLAlchemy session, closed by its dependency.

```text
app/
  main.py               # routes and application lifespan
  database.py           # engine and session dependency
  models.py             # employee table
  schemas.py            # request/response validation
tests/
  conftest.py           # isolated database and HTTP client fixtures
  test_employees.py     # CRUD, validation and error handling
.github/workflows/
  ci.yml                # PostgreSQL integration tests
Dockerfile              # runtime and test build targets
compose.yaml            # API, PostgreSQL and isolated test services
requirements*.in        # dependency constraints
requirements*.txt       # pinned dependencies
```

## Tests

Run the API suite against a separate PostgreSQL database:

```sh
docker compose --profile test run --build --rm tests
docker compose --profile test stop db-test
```

Unit tests validate schemas, update semantics and error handling with mocked sessions.
API tests cover CRUD, search, departments, statistics, health and validation using an isolated database.
The test database uses temporary storage and does not share the application database volume.
GitHub Actions runs the suite against a PostgreSQL service on pushes and pull requests.

For a quick local check with temporary SQLite instead of PostgreSQL:

```sh
python -m venv .venv
# Linux/macOS:
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

On Windows, replace `.venv/bin/python` with `.venv\Scripts\python.exe`.
SQLite is used only if `DATABASE_URL` is unset. PostgreSQL test database names must
end in `_test`; tests recreate tables and must never point at valuable data.

### Allure statistics and detailed results

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -c pytest.ini --alluredir allure-results --clean-alluredir --cov=app --cov-report=term-missing
npx --yes allure-commandline@2.46.2 generate allure-results --clean --single-file -o allure-report
```

Report generation requires Node.js/npm and Java 21 (configured automatically in CI).
Open `allure-report/index.html` directly in a browser. The standalone HTML includes
pass/fail counts, durations, test suites, parameters, assertion failures and HTTP request/response
attachments from the API tests. These attachments use synthetic data from the disposable test database.

To run only unit tests: `python -m pytest -m unit --alluredir allure-results --clean-alluredir`.
To run only API tests: `python -m pytest -m api --alluredir allure-results --clean-alluredir`.

After a GitHub Actions run, open **Actions > CI > the run > Artifacts** and download
`allure-report-<run number>`. Unzip it and open `allure-report/index.html`.
The artifact also contains raw Allure JSON and `coverage.xml`; reports are retained for 30 days.
Reports are generated even if tests fail. Test failure still marks the CI run as failed.
Historical trends require retaining previous runs' history and are not configured here.

## Load testing with Locust

`locustfile.py` exercises all 10 operations: directory browsing and a full create/read/
replace/patch/delete lifecycle. It creates synthetic records and deletes only its own records.
It groups dynamic employee URLs in the report and waits 1–3 seconds between tasks.

Run the load generator on your computer against your own deployed API:

```sh
python -m pip install -r requirements-load.txt
python -m locust --host https://YOUR-APP.onrender.com
```

Open http://localhost:8089 and start with 5 users and a spawn rate of 1 user per second.
Watch requests/second, failures, and response-time percentiles (especially p95).
The API itself stays on Render; the load generator does not require Docker.
Wake the Free service by opening `/docs` before measuring steady-state performance.
Measurements on Free instances reflect that hosting tier's limits.

For a bounded 60-second run with an HTML report:

```sh
python -m locust --host https://YOUR-APP.onrender.com --headless -u 5 -r 1 -t 60s --html work/load-report.html
```

Create the `work` directory first. See the [Locust quick start](https://docs.locust.io/en/stable/quickstart.html).

## Configuration and operations

Defaults work without `.env`. To customize them, copy `.env.example` to `.env`
before first startup:

| Variable | Default | Purpose |
| --- | --- | --- |
| `API_PORT` | `8000` | Local API port |
| `POSTGRES_PASSWORD` | `employeeapi_local_password` | Local development database password |

Use letters, digits and underscores for the password: Compose embeds it in the connection URL.
Changing `.env` does not change credentials in an existing database volume.
The application receives its full SQLAlchemy connection URL via `DATABASE_URL`.

```sh
docker compose logs -f api
docker compose ps
docker compose down
```

`down` preserves data. `docker compose down -v` permanently deletes the database volume.

## Scope and tradeoffs

The service uses synchronous SQLAlchemy sessions. `create_all` creates missing tables;
existing schema changes require migrations. Authentication, authorization and production
deployment configuration are outside the current scope. Before deploying, add migrations,
access control and environment-specific secret management.
