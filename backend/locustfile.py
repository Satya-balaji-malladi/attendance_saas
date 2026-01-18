from locust import HttpUser, task, between
from datetime import datetime

class AttendanceUser(HttpUser):
    wait_time = between(1, 5)

    @task
    def health_check(self):
        self.client.get("/health")

    # @task(2)
    # def mark_attendance(self):
    #     # Requires valid setup, mocking for now
    #     self.client.post("/api/mark-attendance", \
    #         data={"class_id": "CS101", "api_key": "test"}, \
    #         files={"image": ("test.jpg", b"fakeImageData", "image/jpeg")})
