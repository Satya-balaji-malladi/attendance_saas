import requests

BASE_URL = "http://localhost:8000"

users = {
    "admin": ("admin@school.com", "admin123", "/api/admin/stats"),
    "hod": ("hod@school.com", "hod123", "/api/admin/users"), 
    "teacher": ("teacher@school.com", "teacher123", "/api/students?class_id=10A"), # assuming class 10A exists or empty
    "student": ("student@school.com", "student123", "/api/my-profile"),
    "parent": ("parent@school.com", "parent123", "/api/my-profile")
}

print(f"{'ROLE':<10} | {'LOGIN':<10} | {'ACCESS':<10} | {'STATUS'}")
print("-" * 50)

for role, (email, pwd, test_endpoint) in users.items():
    s = requests.Session()
    
    # 1. Login
    try:
        res = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pwd})
        if res.status_code == 200:
            data = res.json()
            token = data.get("user_id") # We use User-ID header based approach due to earlier changes
            role_rec = data.get("role")
            
            login_status = "PASS"
        else:
            print(f"{role:<10} | FAIL ({res.status_code}) | -          | Login Failed")
            continue
    except Exception as e:
        print(f"{role:<10} | ERROR      | -          | {str(e)[:20]}")
        continue

    # 2. Access Protected Resource
    try:
        # Use User-ID header for auth as per our logic
        headers = {"User-ID": token}
        res_api = s.get(f"{BASE_URL}{test_endpoint}", headers=headers)
        
        if res_api.status_code == 200:
            access_status = "PASS"
            final = "✅ OK"
        elif res_api.status_code == 403:
             access_status = "403"
             final = "⚠️ Perms"
        else:
             access_status = f"{res_api.status_code}"
             final = "❌ Fail"

        print(f"{role:<10} | {login_status:<10} | {access_status:<10} | {final}")

    except Exception as e:
        print(f"{role:<10} | PASS       | ERROR      | {str(e)[:20]}")
