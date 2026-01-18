import requests
try:
    s = requests.Session()
    # Login as student_test (S1001)
    # The seeded student usually has email: student@school.com
    resp = s.post('http://localhost:8000/api/auth/login', json={"email": "student@school.com", "password": "student123"})
    if resp.status_code != 200:
        print(f"Login failed: {resp.text}")
        exit()
        
    uid = resp.json()["user_id"]
    r = s.get('http://localhost:8000/api/student/coach', headers={'User-ID': uid})
    
    data = r.json()
    print(f"Status: {r.status_code}")
    print(f"Attendance: {data['stats']['attendance']}%")
    print(f"Classes Missed: {data['classes_missed']}")
except Exception as e:
    print(e)
