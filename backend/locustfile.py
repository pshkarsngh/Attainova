"""Locust load test for the production API.

Run from backend/:
    locust -f locustfile.py --host http://localhost:8000

Recommended: run against Docker stack with 1000+ concurrent users.
"""

from locust import HttpUser, between, task

DEMO_EMAIL = "student1@college.edu"
DEMO_PASSWORD = "Student@12345"


class StudentUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        response = self.client.post(
            "/api/v1/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            name="auth:login",
        )
        self.headers = {}
        if response.ok:
            token = response.json().get("access_token")
            if token:
                self.headers["Authorization"] = f"Bearer {token}"

    @task(4)
    def health(self):
        self.client.get("/health", name="system:health")

    @task(3)
    def me(self):
        if self.headers:
            self.client.get("/api/v1/auth/me", headers=self.headers, name="auth:me")

    @task(2)
    def exams(self):
        if self.headers:
            self.client.get("/api/v1/student/exams", headers=self.headers, name="student:exams")

    @task(1)
    def refresh_token(self):
        self.client.post(
            "/api/v1/auth/refresh",
            json={},
            name="auth:refresh",
        )
