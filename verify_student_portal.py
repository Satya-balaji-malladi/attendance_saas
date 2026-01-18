import requests
import json

BASE_URL = "http://localhost:8000"

def run_student_sim():
    print("--- 🧑‍🎓 SIMULATING STUDENT USER ---")
    
    # 1. Login
    s = requests.Session()
    login_payload = {"email": "student@school.com", "password": "student123"}
    resp = s.post(f"{BASE_URL}/api/auth/login", json=login_payload)
    
    if resp.status_code != 200:
        print(f"❌ Login Failed: {resp.text}")
        return
    
    user_data = resp.json()
    user_id = user_data["user_id"]
    headers = {"User-ID": user_id} # Simulating the frontend header
    print(f"✅ Logged in as: {user_data['name']} ({user_id})")
    
    # 2. Check Coach/Stats
    print("\n[AI COACH]")
    r = s.get(f"{BASE_URL}/api/student/coach", headers=headers)
    if r.status_code == 200:
        d = r.json()
        print(f"   Attendance: {d['stats']['attendance']}%")
        print(f"   Focus Avg:  {d['stats']['focus']}")
        print(f"   Message:    {d['messages'][0] if d['messages'] else 'None'}")
    else:
        print(f"❌ Coach Valid Failed: {r.status_code}")

    # 3. Check Timetable
    # User might have 'grade' directly, or we check linked_student logic
    class_id = user_data.get("grade") 
    linked_id = user_data.get("linked_student_id")
    
    # If grade is null in users table, we assume logic elsewhere or manual mapping
    # For 'student_test', we know they are S1001. We should check if S1001 has class in students table if user table is empty.
    print(f"\n[TIMETABLE] User Grade: {class_id}, Linked ID: {linked_id}")
    
    # Force use of known class for S1001 if missing (since we seeded it in students table)
    if not class_id and linked_id == "S1001":
         class_id = "CSE-A"

    if class_id:
        r = s.get(f"{BASE_URL}/api/academics/timetable/{class_id}", headers=headers)
        if r.status_code == 200:
            tt = r.json()
            print(f"   Entries Found: {len(tt)}")
            for t in tt:
                 print(f"   - {t['day']} {t['start_time']}: {t['subject_name']} ({t['teacher_id']})")
        else:
            print(f"❌ Timetable Failed: {r.status_code}")
    else:
        print("   ⚠️ No Class ID assigned to user, skipping.")

    # 4. Check Marks
    target_student_id = user_data.get("linked_student_id") or user_id
    print(f"\n[MARKS] Fetching for: {target_student_id}")
    r = s.get(f"{BASE_URL}/api/academics/marks/student/{target_student_id}", headers=headers)
    if r.status_code == 200:
        marks = r.json()
        print(f"   Records Found: {len(marks)}")
        for m in marks:
            print(f"   - {m['subject_name']}: {m['marks_obtained']}/{m['max_marks']} ({m['exam_title']})")
    else:
        print(f"❌ Marks Failed: {r.status_code}")
        
    # 5. Check Notices
    print(f"\n[NOTICES]")
    r = s.get(f"{BASE_URL}/api/communication/notices?audience=student", headers=headers)
    if r.status_code == 200:
        n = r.json()
        print(f"   Notices Found: {len(n)}")
        for x in n:
            print(f"   - {x['date']}: {x['title']}")
    else:
        print(f"❌ Notices Failed: {r.status_code}")

if __name__ == "__main__":
    run_student_sim()
