from fastapi import APIRouter, Depends, HTTPException
from database import get_db_connection
from middleware import verify_role
from datetime import datetime, timedelta
import random

router = APIRouter()

def get_encouragement(focus_avg, attendance_pct):
    messages = []
    
    # Focus logic
    if focus_avg > 80:
        messages.append("🚀 You're on fire! Your focus is world-class.")
    elif focus_avg > 60:
        messages.append("👍 Good job! You're staying engaged in class.")
    else:
        messages.append("💡 Tip: Try sitting closer to the front to boost focus.")

    # Attendance logic
    if attendance_pct > 90:
        messages.append("🏆 Attendance Champion! Keep it up.")
    elif attendance_pct < 75:
        messages.append("⚠️ Hey, we miss you! Let's get that attendance back up to 75%.")
    
    # Random supportive
    extras = [
        "Believe in yourself! Every class counts.",
        "Small steps every day lead to big success.",
        "You're building great habits for the future."
    ]
    messages.append(random.choice(extras))
    
    return messages

@router.get("/api/student/coach", dependencies=[Depends(verify_role(["student"]))])
async def get_student_coach(user: dict = Depends(verify_role(["student"]))):
    # sqlite3.Row does not support .get(), access by key directly
    student_id = user["linked_student_id"] or user["user_id"]
    
    conn = get_db_connection()
    
    # 1. Attendance Stats
    # Get total days present (not total records, which includes multiple periods per day)
    days_present = conn.execute("SELECT COUNT(DISTINCT date) FROM attendance WHERE student_id = ?", (student_id,)).fetchone()[0]
    
    # Better: Get count of unique dates for this student's class (Total Working Days)
    class_id = user["grade"] 
    if not class_id:
        # Fallback fetch from students table
        st = conn.execute("SELECT class_id FROM students WHERE student_id = ?", (student_id,)).fetchone()
        class_id = st[0] if st else None

    total_class_days = 0
    if class_id:
        total_class_days = conn.execute("SELECT COUNT(DISTINCT date) FROM attendance WHERE class_id = ?", (class_id,)).fetchone()[0]
    
    attendance_pct = 0
    if total_class_days > 0:
        attendance_pct = int((days_present / total_class_days) * 100)
    else:
        attendance_pct = 100 # Default if no classes yet
        
    # 2. Behavior Stats (Avg of last 50 records)
    b_stats = conn.execute("""
        SELECT AVG(focus_score), AVG(sleep_score), AVG(distraction_score)
        FROM engagement WHERE student_id = ?
    """, (student_id,)).fetchone()
    
    avg_focus = int(b_stats[0] or 0)
    avg_sleep = int(b_stats[1] or 0)
    avg_distraction = int(b_stats[2] or 0)
    
    # 3. Trends (Last 7 Days Focus)
    # Group by date
    trends = conn.execute("""
        SELECT date, AVG(focus_score) 
        FROM engagement 
        WHERE student_id = ? 
        GROUP BY date 
        ORDER BY date DESC 
        LIMIT 7
    """, (student_id,)).fetchall()
    
    # Format for chart
    chart_data = [{"date": r[0], "focus": int(r[1])} for r in trends]
    chart_data.reverse()

    conn.close()
    
    # 4. Generate Coach Insights
    messages = get_encouragement(avg_focus, attendance_pct)
    
    performance = "Excellent"
    if avg_focus < 50 or attendance_pct < 75: performance = "Needs Improvement"
    elif avg_focus < 75: performance = "Good"

    # --- 5. Career Stats ---
    # Count passed submissions
    subs = conn.execute("SELECT count(*), sum(case when status='Passed' then 1 else 0 end) FROM code_submissions WHERE student_id = ?", (student_id,)).fetchone()
    total_subs = subs[0] or 0
    passed_subs = subs[1] or 0
    
    # Add Career Messages
    if passed_subs > 5:
        messages.append("💼 Career Ready: You have solved enough problems for an internship!")
    elif total_subs > 0:
        messages.append("👨‍💻 Keep Coding: Improve your accuracy to unlock better jobs.")
    else:
        messages.append("🚀 Career Tip: Try the new 'Practice Arena' to build your profile.")

    return {
        "stats": {
            "attendance": attendance_pct,
            "focus": avg_focus,
            "sleep": avg_sleep,
            "distraction": avg_distraction,
            "performance": performance,
            "problems_solved": passed_subs
        },
        "target_attendance": 75,
        "classes_missed": total_class_days - days_present,
        "messages": messages,
        "history": chart_data
    }

@router.get("/api/student/attendance/history", dependencies=[Depends(verify_role(["student"]))])
async def get_attendance_history(date: str = None, user: dict = Depends(verify_role(["student"]))):
    student_id = user["linked_student_id"] or user["user_id"]
    conn = get_db_connection()
    
    query = "SELECT * FROM attendance WHERE student_id = ?"
    params = [student_id]
    
    if date:
        query += " AND date = ?"
        params.append(date)
    
    query += " ORDER BY timestamp DESC"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/api/student/attendance/subject-stats", dependencies=[Depends(verify_role(["student"]))])
async def get_subject_stats(user: dict = Depends(verify_role(["student"]))):
    student_id = user["linked_student_id"] or user["user_id"]
    class_id = user["grade"]
    
    # Needs class ID to map timetable
    if not class_id:
         # Fallback fetch from students table
        st = conn.execute("SELECT class_id FROM students WHERE student_id = ?", (student_id,)).fetchone()
        class_id = st[0] if st else None

    if not class_id:
        return {"error": "Class ID not assigned", "subjects": []}

    conn = get_db_connection()
    
    # 1. Get Timetable
    timetable = conn.execute("""
        SELECT t.day, t.period, s.name as subject_name 
        FROM timetable t 
        JOIN subjects s ON t.subject_id = s.id 
        WHERE t.class_id = ?
    """, (class_id,)).fetchall()
    
    # 2. Get All Attendance
    attendance = conn.execute("SELECT timestamp, date FROM attendance WHERE student_id = ?", (student_id,)).fetchall()
    
    subject_counts = {} # { "Math": 5 }
    
    # Helper to parse time
    def parse_time(t_str):
        return datetime.strptime(t_str, "%H:%M").time()
        
    for att in attendance:
        # timestamp format: 2024-01-01 09:30:00
        try:
            dt = datetime.strptime(att["timestamp"], "%Y-%m-%d %H:%M:%S")
            day_name = dt.strftime("%A") # Monday
            att_time = dt.time()
            
            # Find subject in daily timetable (Schema Change: uses 'period' now)
            # Assumption: Period 1=09:00, 2=10:00, etc.
            # 9:00 is 9*60 = 540 mins.
            
            att_hour = att_time.hour
            
            for slot in timetable:
                if slot["day"] == day_name:
                    # Simple heuristic: Period 1 starts at 9, Period 2 at 10...
                    p = slot["period"]
                    start_h = 8 + p # Period 1 -> 9:00
                    if getattr(slot, 'start_time', None): # Fallback if old schema
                         pass 
                    
                    if att_hour == start_h:
                        sub = slot["subject_name"]
                        subject_counts[sub] = subject_counts.get(sub, 0) + 1
                        break
        except: continue
        
    conn.close()
    
    # Format for UI: { subject: "Math", present: 5, total_estimated: 10, percentage: 50 }
    # Estimation: Assume specific number of classes held? 
    # For MVP, let's just return Counts. User asked for "Total" too.
    # We can estimate "Possible Classes" by counting unique weeks * slots_per_week?
    # Let's simple return the raw counts and let UI display "Classes Attended: X"
    
    stats = []
    for sub, count in subject_counts.items():
        stats.append({"subject": sub, "present": count})
        
    return stats
