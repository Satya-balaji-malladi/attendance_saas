import sqlite3

def seed():
    conn = sqlite3.connect("backend/attendance_v2.db")
    try:
        # Check if table exists first
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='coding_problems'")
        if not cursor.fetchone():
            print("Table coding_problems missing. Skipping seed.")
            return

        cnt = conn.execute("SELECT count(*) FROM coding_problems").fetchone()[0]
        if cnt == 0:
            print("Seeding problems...")
            conn.execute("INSERT INTO coding_problems (title, description, difficulty, starter_code, language) VALUES (?, ?, ?, ?, ?)", 
                           ("Sum of Two Numbers", "Write a function that returns the sum of a and b.", "Easy", "def solve(a, b):\n    return a + b", "python"))
            conn.execute("INSERT INTO coding_problems (title, description, difficulty, starter_code, language) VALUES (?, ?, ?, ?, ?)", 
                           ("Check Palindrome", "Return True if string s is a palindrome.", "Medium", "def is_palindrome(s):\n    return s == s[::-1]", "python"))
            conn.commit()
            print("Seeded.")
    except Exception as e:
        print(e)
    finally:
        conn.close()

if __name__ == "__main__":
    seed()
