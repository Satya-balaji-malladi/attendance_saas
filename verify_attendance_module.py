import sqlite3
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"

def seed_logs():
    print("LOG: Seeding Dummy Attendance Logs...")
    conn = sqlite3.connect("backend/attendance_v2.db")
    # Add logs for S1001 matching Timetable slots
    # Monday 09:30 (Math), Monday 10:30 (CS)
    today = datetime.now().strftime("%Y-%m-%d")
    
    logs = [
        ("S1001", "CSE-A", f"{today} 09:30:00", today),
        ("S1001", "CSE-A", f"{today} 10:30:00", today),
    ]
    for st, cl, ts, dt in logs:
        conn.execute("INSERT INTO attendance (student_id, class_id, timestamp, date, confidence) VALUES (?, ?, ?, ?, ?)",
                     (st, cl, ts, dt, 0.99))
    conn.commit()
    conn.close()

def check_endpoints():
    s = requests.Session()
    # Login
    resp = s.post(f"{BASE_URL}/api/auth/login", json={"email": "student@school.com", "password": "student123"})
    uid = resp.json()["user_id"]
    headers = {"User-ID": uid}
    
    today = datetime.now().strftime("%Y-%m-%d")
    
    # 1. History
    print("\n[HISTORY CHECK]")
    r = s.get(f"{BASE_URL}/api/student/attendance/history?date={today}", headers=headers)
    print(r.json())
    
    # 2. Subject Stats
    print("\n[STATS CHECK]")
    r = s.get(f"{BASE_URL}/api/student/attendance/subject-stats", headers=headers)
    print(r.json())

if __name__ == "__main__":
    seed_logs()
    check_endpoints()
