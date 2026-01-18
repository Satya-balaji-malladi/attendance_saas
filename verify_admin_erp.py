import requests
import json

BASE_URL = "http://localhost:8000"

def run():
    s = requests.Session()
    # 1. Login as Admin
    resp = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@school.com", "password": "admin123"})
    if resp.status_code != 200:
        print("Login failed")
        return
    
    uid = resp.json()["user_id"]
    headers = {"User-ID": uid}
    print("✅ Admin Logged In")

    # 2. Add Subject
    sub_payload = {"id": "SUB-TEST", "name": "Test Subject", "class_id": "CSE-A", "teacher_id": "teacher1"}
    r = s.post(f"{BASE_URL}/api/admin/subject", json=sub_payload, headers=headers)
    print(f"Add Subject: {r.status_code}")

    # 3. Add Timetable
    tt_payload = {"class_id": "CSE-A", "day": "Friday", "period": 1, "subject_id": "SUB-TEST", "teacher_id": "teacher1"}
    r = s.post(f"{BASE_URL}/api/admin/timetable", json=tt_payload, headers=headers)
    print(f"Add Timetable: {r.status_code}")

    # 4. Post Notice
    not_payload = {"title": "Test Notice", "message": "Hello World", "target": "all"}
    r = s.post(f"{BASE_URL}/api/admin/notice", json=not_payload, headers=headers)
    print(f"Post Notice: {r.status_code}")

if __name__ == "__main__":
    run()
