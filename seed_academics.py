import sqlite3
import os
from datetime import datetime

DB_NAME = os.path.join("backend", "attendance_v2.db")

def seed():
    conn = sqlite3.connect(DB_NAME)
    
    # 1. Subjects
    subjects = [
        ("SUB101", "Mathematics", "DEPT01"),
        ("SUB102", "Physics", "DEPT01"),
        ("SUB103", "Computer Science", "DEPT01"),
        ("SUB104", "English", "DEPT02")
    ]
    for sid, name, dept in subjects:
        try:
            conn.execute("INSERT INTO subjects (id, name, dept_id) VALUES (?, ?, ?)", (sid, name, dept))
            print(f"Added Subject: {name}")
        except: pass

    # 2. Timetable (Class 10-A, or whatever class our test student is in)
    # Check student class first
    row = conn.execute("SELECT class_id FROM students WHERE student_id='S1001'").fetchone()
    class_id = row[0] if row else "CSE-A" # Fallback

    timetable = [
        (class_id, "SUB101", "Monday", "09:00", "10:00", "teacher_test"),
        (class_id, "SUB103", "Monday", "10:00", "11:00", "teacher_test"),
        (class_id, "SUB102", "Tuesday", "09:00", "10:00", "teacher_test"),
        (class_id, "SUB104", "Wednesday", "11:00", "12:00", "teacher_test"),
    ]
    
    for cls, sub, day, start, end, tchr in timetable:
        conn.execute("INSERT INTO timetable (class_id, subject_id, day, start_time, end_time, teacher_id) VALUES (?, ?, ?, ?, ?, ?)",
                     (cls, sub, day, start, end, tchr))

    # 3. Marks (for S1001)
    marks = [
        ("S1001", "SUB101", "Midterm Exam", 85, 100),
        ("S1001", "SUB103", "Practical Lab", 48, 50),
        ("S1001", "SUB102", "Weekly Quiz", 18, 20),
        ("S1001", "SUB104", "Essay", 72, 100)
    ]
    for st, sub, exam, obt, maxm in marks:
        conn.execute("INSERT INTO marks (student_id, subject_id, exam_title, marks_obtained, max_marks) VALUES (?, ?, ?, ?, ?)",
                     (st, sub, exam, obt, maxm))

    # 4. Notices
    notices = [
        ("Midterm Exams approaching", "Please collect your admit cards from the office.", "all", datetime.now().strftime("%Y-%m-%d")),
        ("Holiday Tomorrow", "College will remain closed tomorrow due to local holiday.", "all", datetime.now().strftime("%Y-%m-%d")),
        ("Code of Conduct", "Strict action will be taken against ragging.", "student", datetime.now().strftime("%Y-%m-%d"))
    ]
    for tit, con, aud, dt in notices:
        conn.execute("INSERT INTO notices (title, content, audience, date, posted_by) VALUES (?, ?, ?, ?, ?)",
                     (tit, con, aud, dt, "Admin"))

    conn.commit()
    conn.close()
    print("✅ Academic Data Seeded!")

if __name__ == "__main__":
    seed()
