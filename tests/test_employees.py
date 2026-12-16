import pytest

pytestmark = pytest.mark.api


def test_full_crud(client, employee_data):
    response = client.post("/employees", json=employee_data)
    assert response.status_code == 201
    created = response.json()
    employee_id = created["id"]
    url = f"/employees/{employee_id}"
    assert response.headers["location"] == url
    assert created["created_at"]
    assert client.get(url).json() == created
    assert client.get("/employees").json() == [created]

    patched = client.patch(url, json={"experience_years": 5})
    assert patched.status_code == 200
    assert patched.json()["experience_years"] == 5
    assert patched.json()["name"] == employee_data["name"]
    assert patched.json()["bio"] == employee_data["bio"]
    assert client.get(url).json()["experience_years"] == 5

    replacement = {**employee_data, "name": "Sam", "experience_years": 0}
    replacement.pop("bio")
    replaced = client.put(url, json=replacement)
    assert replaced.status_code == 200
    assert replaced.json()["bio"] is None
    assert replaced.json()["name"] == "Sam"
    assert replaced.json()["created_at"] == created["created_at"]

    deleted = client.delete(url)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(url).status_code == 404
    assert client.get("/employees").json() == []


@pytest.mark.parametrize("method,payload", [("get", None), ("delete", None), ("put", "full"), ("patch", {"job_title": "Backend Developer"})])
def test_missing_employee(client, employee_data, method, payload):
    kwargs = {} if payload is None else {"json": employee_data if payload == "full" else payload}
    assert getattr(client, method)("/employees/999", **kwargs).status_code == 404


@pytest.mark.parametrize("patch", [{}, {"name": None}, {"experience_years": None}, {"experience_years": 61}, {"experience_years": -1}, {"experience_years": True}, {"experience_years": "2"}, {"name": "   "}, {"unknown": 1}])
def test_invalid_patch_does_not_mutate(client, employee_data, patch):
    created = client.post("/employees", json=employee_data).json()
    url = f"/employees/{created['id']}"
    assert client.patch(url, json=patch).status_code == 422
    assert client.get(url).json() == created


def test_bio_can_be_cleared(client, employee_data):
    created = client.post("/employees", json=employee_data).json()
    result = client.patch(f"/employees/{created['id']}", json={"bio": None})
    assert result.status_code == 200
    assert result.json()["bio"] is None


def test_put_requires_full_data(client, employee_data):
    created = client.post("/employees", json=employee_data).json()
    url = f"/employees/{created['id']}"
    assert client.put(url, json={"name": "New name"}).status_code == 422
    assert client.get(url).json() == created


def test_create_validation(client, employee_data):
    for invalid in ({"name": ""}, {"experience_years": 61}, {"job_title": None}, {"extra": 1}):
        assert client.post("/employees", json={**employee_data, **invalid}).status_code == 422
    assert client.get("/employees").json() == []


def test_pagination_and_path_validation(client, employee_data):
    first = client.post("/employees", json=employee_data).json()
    second = client.post("/employees", json={**employee_data, "name": "Second"}).json()
    assert client.get("/employees?offset=0&limit=1").json() == [first]
    assert client.get("/employees?offset=1&limit=1").json() == [second]
    assert client.get("/employees?offset=2").json() == []
    for query in ("limit=0", "limit=101", "offset=-1"):
        assert client.get(f"/employees?{query}").status_code == 422
    assert client.get("/employees/0").status_code == 422
    assert client.get("/employees/abc").status_code == 422
