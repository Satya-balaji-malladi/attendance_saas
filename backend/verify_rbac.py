import requests
import uuid

BASE_URL = "http://localhost:8000/api"

def print_result(test_name, success, msg=""):
    icon = "✅" if success else "❌"
    print(f"{icon} {test_name}: {msg}")

def run_tests():
    print("🚀 Starting RBAC Verification Tests...")
    
    # 1. Login Admin
    print("\n--- 1. Auth ---")
    admin_login = requests.post(f"{BASE_URL}/auth/login", json={"email": "admin@school.com", "password": "admin123"})
    if admin_login.status_code == 200:
        print_result("Admin Login", True, "Token/User received")
        admin_id = admin_login.json()["user_id"]
    else:
        print_result("Admin Login", False, f"Status {admin_login.status_code}")
        return

    # 2. Register Users (Teacher, Student)
    # Using generic register endpoint
    teacher_email = f"teacher_{uuid.uuid4()}@test.com"
    teacher_pass = "pass123"
    r_teacher = requests.post(f"{BASE_URL}/auth/register", json={
        "user_id": str(uuid.uuid4()), "name": "Test Teacher", "email": teacher_email, "password": teacher_pass, "role": "teacher", "grade": "10-A"
    })
    print_result("Register Teacher", r_teacher.status_code == 200)

    student_email = f"student_{uuid.uuid4()}@test.com"
    student_pass = "pass123"
    student_uid = str(uuid.uuid4())
    r_student = requests.post(f"{BASE_URL}/auth/register", json={
        "user_id": student_uid, "name": "Test Student", "email": student_email, "password": student_pass, "role": "student", "linked_student_id": "STU_100"
    })
    print_result("Register Student", r_student.status_code == 200)

    # Login as Teacher
    teacher_login = requests.post(f"{BASE_URL}/auth/login", json={"email": teacher_email, "password": teacher_pass})
    teacher_id = teacher_login.json()["user_id"] if teacher_login.status_code == 200 else None
    
    # Login as Student
    student_login = requests.post(f"{BASE_URL}/auth/login", json={"email": student_email, "password": student_pass})
    student_id_user = student_login.json()["user_id"] if student_login.status_code == 200 else None

    # 3. Test RBAC on /students
    print("\n--- 2. Resource Access (/students) ---")
    
    # Admin viewing all
    r = requests.get(f"{BASE_URL}/students", headers={"User-ID": admin_id})
    print_result("Admin view students", r.status_code == 200)

    # Teacher viewing own class
    r = requests.get(f"{BASE_URL}/students?class_id=10-A", headers={"User-ID": teacher_id})
    print_result("Teacher view own class", r.status_code == 200)

    # Teacher viewing other class
    r = requests.get(f"{BASE_URL}/students?class_id=11-B", headers={"User-ID": teacher_id})
    print_result("Teacher view other class", r.status_code == 403, "Should be Forbidden")

    # Student viewing students (Should be allowed if logic permits or forbidden if strict - My code didn't strictly forbid, let's see default)
    # Ah, get_students in students.py has Depends(verify_role(["admin", "hod", "teacher"]))
    # So student should be 403
    r = requests.get(f"{BASE_URL}/students", headers={"User-ID": student_id_user})
    print_result("Student view students list", r.status_code == 403, "Should be Forbidden")

    # 4. Test RBAC on /attendance
    print("\n--- 3. Resource Access (/attendance) ---")
    # Teacher view own class
    r = requests.get(f"{BASE_URL}/attendance/10-A/2026-01-10", headers={"User-ID": teacher_id})
    print_result("Teacher view attendance", r.status_code == 200)

    # Student view OWN attendance
    # endpoint: /attendance/{class_id}/{date}
    r = requests.get(f"{BASE_URL}/attendance/10-A/2026-01-10", headers={"User-ID": student_id_user})
    print_result("Student view attendance", r.status_code == 200, "Should be allowed (filtered)")

    # Student view OTHER class attendance (should be empty or 403 or filtered to empty)
    # My code filters by student_id linked to user. So even if they ask for another class, they get empty if they aren't in it, or empty if no records match their ID.
    r = requests.get(f"{BASE_URL}/attendance/11-B/2026-01-10", headers={"User-ID": student_id_user})
    # This might return 200 but [] because of filter
    print_result("Student view irrelevant attendance", r.status_code == 200)


    print("\n✅ Verification Complete")

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"❌ Test Failed: {e}")
