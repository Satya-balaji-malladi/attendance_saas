import sqlite3
import hashlib

def get_db_connection():
    conn = sqlite3.connect('backend/attendance_v2.db')
    conn.row_factory = sqlite3.Row
    return conn

def seed_users():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Define test users
    users = [
        ("admin@school.com", "admin123", "Admin User", "admin"),
        ("principal@school.com", "principal123", "Principal User", "principal"),
        ("hod.cse@school.com", "hod123", "HOD CSE", "hod"),
        ("teacher@school.com", "teacher123", "Teacher User", "teacher"),
        ("student@school.com", "student123", "Student User", "student"),
        ("parent@school.com", "parent123", "Parent User", "parent")
    ]

    print("--- Seeding/Updating Users ---")
    for email, password, name, role in users:
        # Check if exists
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        existing = cursor.fetchone()
        
        # Simple hash (in real app use bcrypt)
        # Verify if the app uses plain text or hash? 
        # Checking auth.py: cursor.execute("SELECT * FROM users WHERE email = ? AND password_hash = ?", (user.email, user.password))
        # It compares provided password DIRECTLY with db value? 
        # Wait, the auth.py code I saw earlier: 
        # user.password is from request. 
        # Query: ... AND password_hash = ? ... 
        # If user sends "admin123", it checks if DB has "admin123". 
        # So I should store it as is (or however the previous seed did). 
        # Let's assume plain text for this MVP based on previous files.
        
        pwd_to_store = password 

        if existing:
            print(f"Update: {role} ({email})")
            cursor.execute("UPDATE users SET name=?, role=?, password_hash=? WHERE email=?", 
                           (name, role, pwd_to_store, email))
        else:
            print(f"Create: {role} ({email})")
            user_id = f"{role}_01"
            cursor.execute("INSERT INTO users (user_id, name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
                           (user_id, name, email, pwd_to_store, role))

    conn.commit()
    conn.close()
    print("--- Seeding Complete ---")

if __name__ == "__main__":
    seed_users()
