import sqlite3

def seed_hod_link():
    conn = sqlite3.connect('backend/attendance_v2.db')
    cursor = conn.cursor()

    print("--- Linking HOD to Department ---")

    # 1. Ensure 'CSE' Department exists and is linked to 'hod' user
    cursor.execute("INSERT OR REPLACE INTO departments (id, name, head_id) VALUES (?, ?, ?)", 
                   ('CSE', 'Computer Science & Eng', 'hod')) # 'hod' is the user_id from seed_roles.py matches 'hod.cse@school.com' logic? 
                   # Wait, verification script said: test_login("hod.cse@school.com", "hod123", "hod")
                   # seed_roles.py: user_id = f"{role}_01" -> "hod_01". 
                   # Let me check verify_logins output again... 
                   # Ah, seed_roles used logic: user_id = f"{role}_01".
                   # So HOD user_id is 'hod_01'.
    
    # Correction:
    cursor.execute("INSERT OR REPLACE INTO departments (id, name, head_id) VALUES (?, ?, ?)", 
                   ('CSE', 'Computer Science & Eng', 'hod_01'))

    # 2. Ensure 'CSE-A' class exists and is linked to 'CSE' department
    cursor.execute("INSERT OR IGNORE INTO classes (id, name, dept_id, teacher_id) VALUES (?, ?, ?, ?)",
                   ('CSE-A', 'CS Section A', 'CSE', 'teacher_01'))

    # 3. Ensure students are in CSE-A
    # We rely on existing students table. If empty, maybe add one.
    cursor.execute("INSERT OR IGNORE INTO students (student_id, name, class_id) VALUES (?, ?, ?)",
                   ('STU001', 'Alice HODTest', 'CSE-A'))

    conn.commit()
    conn.close()
    print("✅ HOD Linkage Complete: HOD_01 -> CSE -> CSE-A")

if __name__ == "__main__":
    seed_hod_link()
