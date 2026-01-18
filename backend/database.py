import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "attendance_v2.db")



def get_db_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        class_id TEXT NOT NULL,
        registered_at TEXT,
        face_registered BOOLEAN DEFAULT 0
    )
    """)

    # Attendance Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        class_id TEXT,
        timestamp TEXT,
        date TEXT,
        confidence REAL,
        marked_by TEXT,
        FOREIGN KEY(student_id) REFERENCES students(student_id)
    )
    """)
    
    # Teachers/API Keys Table (Simple auth)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teachers (
        id TEXT PRIMARY KEY,
        password_hash TEXT,
        api_key TEXT
    )
    """)

    # Behavior/Engagement Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS engagement (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        class_id TEXT,
        timestamp TEXT,
        date TEXT,
        focus_score INTEGER,
        sleep_score INTEGER,
        distraction_score INTEGER,
        FOREIGN KEY(student_id) REFERENCES students(student_id)
    )
    """)

    # Users Table (RBAC)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT UNIQUE,  -- For easy human readable ID like 'admin', 'teacher1'
        grade TEXT,           -- '10A', '10B' etc (renamed from class_id to avoid conflict/confusion)
        name TEXT,
        email TEXT UNIQUE,
        password_hash TEXT,
        role TEXT,           -- admin, hod, teacher, student, parent
        linked_student_id TEXT -- for parent role
    )
    """)

    # Seed Admin User if not exists
    cursor.execute("SELECT * FROM users WHERE role = 'admin'")
    if not cursor.fetchone():
        # Default admin: admin@school.com / admin123
        cursor.execute("""
        INSERT INTO users (user_id, name, email, password_hash, role)
        VALUES (?, ?, ?, ?, ?)
        """, ("admin", "Super Admin", "admin@school.com", "admin123", "admin"))
        print("✅ seeded default admin user.")

    conn.commit()
    
    # --- Phase 6: Academic Tables ---
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS departments (
        id TEXT PRIMARY KEY, -- e.g. 'CSE', 'ECE'
        name TEXT NOT NULL,
        head_id TEXT -- References users(user_id) where role='hod'
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS classes (
        id TEXT PRIMARY KEY, -- e.g. 'CSE-A', '10-A'
        name TEXT NOT NULL,
        dept_id TEXT,
        teacher_id TEXT, -- References users(user_id) where role='teacher'
        FOREIGN KEY(dept_id) REFERENCES departments(id)
    )
    """)
    
    # --- Phase 8: Digital College ERP Tables ---
    
    
    # 1. Subjects (Updated for Admin Control)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS subjects (
        id TEXT PRIMARY KEY, 
        name TEXT NOT NULL,
        class_id TEXT,
        teacher_id TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id)
    )
    """)

    # 2. Timetable (Updated with Periods)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id TEXT,
        day TEXT, -- 'Monday'
        period INTEGER, -- 1, 2, 3...
        subject_id TEXT,
        teacher_id TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(subject_id) REFERENCES subjects(id)
    )
    """)

    # 3. Marks / Results
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        subject_id TEXT,
        exam_title TEXT, -- 'Midterm', 'Finals', 'Quiz 1'
        marks_obtained REAL,
        max_marks REAL,
        FOREIGN KEY(student_id) REFERENCES students(student_id),
        FOREIGN KEY(subject_id) REFERENCES subjects(id)
    )
    """)

    # 4. Assignments
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id TEXT,
        subject_id TEXT,
        title TEXT,
        description TEXT,
        due_date TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id),
        FOREIGN KEY(subject_id) REFERENCES subjects(id)
    )
    """)

    # 5. Notices (Updated cols)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        message TEXT,
        target TEXT, -- 'all', 'student', 'teacher', 'parent'
        created_at TEXT
    )
    """)
    
    # 6. Fees (Operations)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        amount REAL,
        due_date TEXT,
        status TEXT, -- 'Paid', 'Pending', 'Overdue'
        FOREIGN KEY(student_id) REFERENCES students(student_id)
    )
    """)

    # 7. Grievances (Support)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS grievances (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT,
        title TEXT,
        description TEXT,
        status TEXT, -- 'Open', 'Resolved'
        admin_response TEXT,
        FOREIGN KEY(student_id) REFERENCES students(student_id)
    )
    """)
    
    conn.commit()
    conn.close()
    print(f"✅ Database {DB_NAME} initialized successfully.")

if __name__ == "__main__":
    init_db()
