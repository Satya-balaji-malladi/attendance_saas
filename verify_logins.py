import requests
import json

BASE_URL = "http://localhost:8000"

def test_login(email, password, role_claim):
    url = f"{BASE_URL}/api/auth/login"
    payload = {
        "email": email,
        "password": password,
        "role": role_claim
    }
    
    try:
        res = requests.post(url, json=payload)
        if res.status_code == 200:
            data = res.json()
            print(f"✅ {role_claim.upper()}: Success (User: {data['name']})")
            return True
        else:
            print(f"❌ {role_claim.upper()}: Failed ({res.status_code}) - {res.text}")
            return False
    except Exception as e:
        print(f"❌ {role_claim.upper()}: Error - {str(e)}")
        return False

def run_tests():
    print("--- Testing Logins ---")
    
    # 1. Admin
    test_login("admin@school.com", "admin123", "admin")
    
    # 2. Principal
    test_login("principal@school.com", "principal123", "principal")

    # 3. HOD
    test_login("hod.cse@school.com", "hod123", "hod")
    
    # 4. Teacher
    test_login("teacher@school.com", "teacher123", "teacher")

    # 5. Student
    test_login("student@school.com", "student123", "student")
    
    # 6. Parent
    test_login("parent@school.com", "parent123", "parent")

    # 7. Negative Test: Wrong Role
    print("\n--- Negative Test ---")
    print("Attempting to login as 'admin' using Student credentials (should fail):")
    test_login("student@school.com", "student123", "admin")

if __name__ == "__main__":
    run_tests()
