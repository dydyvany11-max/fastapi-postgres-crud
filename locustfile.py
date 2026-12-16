"""Run against your own deployed API with: locust --host https://YOUR-APP.onrender.com"""
from uuid import uuid4

from locust import HttpUser, between, task


class DirectoryUser(HttpUser):
    wait_time = between(1, 3)

    @task(4)
    def browse_directory(self):
        self.client.get("/employees", params={"limit": 20})
        self.client.get("/employees/search", params={"q": "Developer"})
        self.client.get("/departments")
        self.client.get("/statistics")
        self.client.get("/health")

    @task(1)
    def employee_lifecycle(self):
        payload = {
            "name": f"Load Test {uuid4().hex[:12]}",
            "job_title": "Backend Developer",
            "department": "Load Testing",
            "experience_years": 3,
            "bio": "Synthetic record created by Locust",
        }
        with self.client.post("/employees", json=payload, catch_response=True) as response:
            if response.status_code != 201:
                response.failure(f"Expected 201, got {response.status_code}")
                return
            try:
                employee_id = response.json()["id"]
            except (ValueError, KeyError, TypeError):
                response.failure("Create response has no employee ID")
                return
        path = f"/employees/{employee_id}"
        try:
            self.client.get(path, name="/employees/{id}")
            self.client.put(path, json={**payload, "job_title": "Senior Developer"}, name="/employees/{id}")
            self.client.patch(path, json={"experience_years": 4}, name="/employees/{id}")
        finally:
            self.client.delete(path, name="/employees/{id}")
