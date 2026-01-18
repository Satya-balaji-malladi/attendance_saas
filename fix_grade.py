import sqlite3
import os

conn = sqlite3.connect("backend/attendance_v2.db")
conn.execute("UPDATE users SET grade='CSE-A' WHERE user_id='student'")
conn.commit()
print("✅ Updated student grade to CSE-A")
conn.close()
