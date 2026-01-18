import requests

try:
    resp = requests.post(
        "http://localhost:8000/api/admin/users",
        headers={"User-ID": "admin"},
        json={
            "user_id": "testUser3",
            "name": "Test User",
            "email": "test3@test.com",
            "password": "123",
            "role": "teacher"
        }
    )
    print(f"Status: {resp.status_code}")
    print(f"Response: {resp.text}")
except Exception as e:
    print(f"Error: {e}")
