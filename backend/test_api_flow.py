import requests
import os

BASE_URL = "http://localhost:8000/api"
IMAGE_PATH = r"C:\Users\DELL\.gemini\antigravity\brain\f564bd61-1d1e-4ad3-9b04-084c89cbe541\test_face_1768057231600.png"

def test_backend():
    print("🚀 Starting Backend Tests...\n")

    # 1. Register Teacher
    print("TEST 1: /auth/register")
    reg_data = {
        "name": "API Tester",
        "email": "apitest@example.com",
        "password": "securepassword"
    }
    # Note: If already exists, this might fail, handled gracefully
    try:
        r = requests.post(f"{BASE_URL}/auth/register", json=reg_data)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 30)

    # 1.1 Login to get API Key
    print("TEST 1.1: /generate-api-key")
    login_data = {
        "teacher_id": "apitest@example.com",
        "password": "securepassword"
    }
    api_key = ""
    try:
        r = requests.post(f"{BASE_URL}/generate-api-key", data=login_data)
        print(f"Status: {r.status_code}")
        resp = r.json()
        print(f"Response: {resp}")
        api_key = resp.get("api_key")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 30)

    if not api_key:
        print("❌ CRITICAL: Could not get API Key. Aborting.")
        return

    # 2. Register Student
    print("TEST 2: /register-student")
    files = {'image': open(IMAGE_PATH, 'rb')}
    data = {
        'name': 'Test Student API',
        'student_id': 'API_123',
        'class_id': 'CS101',
        'api_key': api_key
    }
    try:
        r = requests.post(f"{BASE_URL}/register-student", data=data, files=files)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 30)

    # 3. Mark Attendance
    print("TEST 3: /mark-attendance")
    # Re-open file pointer
    files = {'image': open(IMAGE_PATH, 'rb')}
    data = {
        'class_id': 'CS101',
        'api_key': api_key
    }
    try:
        r = requests.post(f"{BASE_URL}/mark-attendance", data=data, files=files)
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 30)

    # 4. Get Attendance Report
    print("TEST 4: /attendance/{class}/{date}")
    import datetime
    today = datetime.date.today().isoformat()
    try:
        r = requests.get(f"{BASE_URL}/attendance/CS101/{today}?api_key={api_key}")
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 30)

if __name__ == "__main__":
    test_backend()
