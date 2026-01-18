import requests
import os
import sys

BASE_URL = "http://localhost:8000"
DB_PATH = os.path.join("backend", "attendance_v2.db")

def print_status(message, status):
    print(f"[{'PASS' if status else 'FAIL'}] {message}")

def check_db():
    if os.path.exists(DB_PATH):
        print_status(f"Database found at {DB_PATH}", True)
        return True
    else:
        print_status(f"Database NOT found at {DB_PATH}", False)
        return False

def check_api_health():
    try:
        resp = requests.get(f"{BASE_URL}/health", timeout=2)
        if resp.status_code == 200:
            print_status("API Health Check", True)
            return True
        else:
            print_status(f"API Health Check (Status: {resp.status_code})", False)
            return False
    except:
        print_status("API Server unreachable", False)
        return False

def check_admin_access():
    try:
        resp = requests.get(f"{BASE_URL}/api/admin/stats", headers={"User-ID": "admin"}, timeout=2)
        if resp.status_code == 200:
            print_status("Admin Access (RBAC)", True)
            return True
        else:
            print_status(f"Admin Access Failed ({resp.status_code})", False)
            return False
    except Exception as e:
        print_status(f"Admin Access Error: {e}", False)
        return False

def run_tests():
    print("--- STARTING SYSTEM AUDIT ---")
    db_ok = check_db()
    api_ok = check_api_health()
    
    if api_ok:
        admin_ok = check_admin_access()
    
    print("--- AUDIT COMPLETE ---")

if __name__ == "__main__":
    run_tests()
