import requests
import json
import time

BASE_URL = "http://localhost:8000"

def run():
    s = requests.Session()
    
    # 1. Admin Login & Post Job
    print("[1] Admin Posting Job...")
    login = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@school.com", "password": "admin123"})
    aid = login.json()["user_id"]
    
    job = {
        "title": "Software Intern",
        "company": "Google",
        "type": "Internship",
        "domain": "AI",
        "last_date": "2024-12-31",
        "link": "https://google.com/careers"
    }
    s.post(f"{BASE_URL}/api/admin/opportunity", json=job, headers={"User-ID": aid})

    # 2. Student Login
    print("[2] Student Log In...")
    login = s.post(f"{BASE_URL}/api/auth/login", json={"email": "student@school.com", "password": "student123"})
    sid = login.json()["user_id"]
    headers = {"User-ID": sid}
    
    # 3. View Jobs
    print("[3] Fetching Jobs...")
    r = s.get(f"{BASE_URL}/student/opportunities", headers=headers)
    print(f"Stats: {r.status_code}, Found: {len(r.json())} jobs")
    
    # 4. View Problems
    print("[4] Fetching Problems...")
    r = s.get(f"{BASE_URL}/student/practice-problems", headers=headers)
    probs = r.json()
    print(f"Found {len(probs)} problems")
    
    # 5. Submit Solution (Sum of Two Numbers)
    # The Mock Runner checks: solve(2, 3) == 5.
    if probs:
        target_prob = next((p for p in probs if "Sum" in p['title']), probs[0])
        print(f"[5] Solving: {target_prob['title']}")
        
        # Valid code
        code = "def solve(a, b):\n    return a + b"
        payload = {"problem_id": target_prob['id'], "language": "python", "code": code}
        
        r = s.post(f"{BASE_URL}/student/submit-code", json=payload, headers=headers)
        print(f"Result: {r.json()}")
        
    # 6. Check Coach Stats
    print("[6] Checking AI Coach Stats...")
    r = s.get(f"{BASE_URL}/api/student/coach", headers=headers)
    stats = r.json()['stats']
    print(f"Problems Solved: {stats.get('problems_solved')}")

if __name__ == "__main__":
    run()
