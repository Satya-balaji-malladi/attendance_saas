import sqlite3
import os

DB_NAME = os.path.join("backend", "attendance_v2.db")

conn = sqlite3.connect(DB_NAME)
# Set teacher's grade (class_id) so they can access student list
conn.execute("UPDATE users SET grade='10A' WHERE user_id='teacher_test'")
conn.commit()
print("Updated teacher_test grade to 10A")
conn.close()
