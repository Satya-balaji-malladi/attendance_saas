import sqlite3
import requests

BASE_URL = "http://localhost:8000/api"

def setup_test_data():
    conn = sqlite3.connect('backend/attendance_v2.db')
    cursor = conn.cursor()
    
    print("--- Setting up Data Isolation Test ---")
    
    # 1. Ensure CSE Dept & HOD (Already done, but ensuring)
    # HOD: hod_01 (CSE)
    
    # 2. Create MECH Dept & HOD
    cursor.execute("INSERT OR REPLACE INTO users (user_id, name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                   ('hod_mech', 'Mech HOD', 'hod.mech@school.com', 'hod123', 'hod'))
    
    cursor.execute("INSERT OR REPLACE INTO departments (id, name, head_id) VALUES (?, ?, ?)",
                   ('MECH', 'Mechanical Engineering', 'hod_mech'))

    # 3. Create Classes
    cursor.execute("INSERT OR IGNORE INTO classes (id, name, dept_id) VALUES (?, ?, ?)", ('CSE-A', 'CS Sec A', 'CSE'))
    cursor.execute("INSERT OR IGNORE INTO classes (id, name, dept_id) VALUES (?, ?, ?)", ('MECH-A', 'Mech Sec A', 'MECH'))

    conn.commit()
    conn.close()

def test_isolation():
    setup_test_data()
    
    print("\n--- Testing HOD Isolation ---")
    
    # Test 1: CSE HOD
    print("\n[TEST 1] CSE HOD Access:")
    res_cse = requests.get(f"{BASE_URL}/hod/live", headers={'User-ID': 'hod_01'})
    if res_cse.status_code == 200:
        data = res_cse.json()
        classes = [c['class_id'] for c in data]
        print(f"CSE HOD sees: {classes}")
        if 'CSE-A' in classes and 'MECH-A' not in classes:
            print("✅ PASSED: CSE HOD sees only CSE classes.")
        else:
            print(f"❌ FAILED: Leak detected! Found {classes}")
    else:
        print(f"Error: {res_cse.text}")

    # Test 2: MECH HOD
    print("\n[TEST 2] MECH HOD Access:")
    res_mech = requests.get(f"{BASE_URL}/hod/live", headers={'User-ID': 'hod_mech'})
    if res_mech.status_code == 200:
        data = res_mech.json()
        classes = [c['class_id'] for c in data]
        print(f"MECH HOD sees: {classes}")
        if 'MECH-A' in classes and 'CSE-A' not in classes:
            print("✅ PASSED: MECH HOD sees only MECH classes.")
        else:
            print(f"❌ FAILED: Leak detected! Found {classes}")
    else:
        print(f"Error: {res_mech.text}")

if __name__ == "__main__":
    test_isolation()
