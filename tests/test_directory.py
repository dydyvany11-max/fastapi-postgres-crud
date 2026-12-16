import pytest

pytestmark = pytest.mark.api


def test_empty_directory_statistics(client):
    assert client.get("/departments").json() == []
    assert client.get("/statistics").json() == {
        "total_employees": 0, "total_departments": 0, "average_experience_years": 0.0,
    }


def test_department_counts_and_statistics(client, employee_data):
    for data in [employee_data, {**employee_data, "name": "Sam", "experience_years": 4},
                 {**employee_data, "name": "Jo", "department": "Support", "experience_years": 3}]:
        assert client.post("/employees", json=data).status_code == 201
    assert client.get("/departments").json() == [
        {"name": "Engineering", "employee_count": 2}, {"name": "Support", "employee_count": 1},
    ]
    assert client.get("/statistics").json() == {
        "total_employees": 3, "total_departments": 2, "average_experience_years": 3.0,
    }


def test_search_case_insensitive_and_department_filter(client, employee_data):
    first = client.post("/employees", json=employee_data).json()
    second = client.post("/employees", json={**employee_data, "department": "Support"}).json()
    assert client.get("/employees/search?q=aLeX").json() == [first, second]
    assert client.get("/employees/search?q=DEVELOPER&department=Support").json() == [second]
    assert client.get("/employees/search?q=alex&offset=1&limit=1").json() == [second]
    assert client.get("/employees/search?q=missing").json() == []


@pytest.mark.parametrize("character", ["%", "_", "/"])
def test_search_treats_special_characters_literally(client, employee_data, character):
    expected = client.post("/employees", json={**employee_data, "name": f"Alex{character}Morgan"}).json()
    client.post("/employees", json=employee_data)
    assert client.get("/employees/search", params={"q": character}).json() == [expected]


@pytest.mark.parametrize("query", ["", "   ", "a" * 101])
def test_search_rejects_invalid_query(client, query):
    assert client.get("/employees/search", params={"q": query}).status_code == 422


def test_health_checks_database_connection(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
