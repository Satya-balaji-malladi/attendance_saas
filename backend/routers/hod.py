from fastapi import APIRouter, HTTPException, Header, Depends
from database import get_db_connection
from datetime import datetime
import random

router = APIRouter()

def get_current_user_dept(conn, user_id):
    # Find department where this user is the HEAD
    dept = conn.execute("SELECT id, name FROM departments WHERE head_id = ?", (user_id,)).fetchone()
    if not dept:
        # Fallback: if user is admin, just pick the first department for demo/debugging
        user = conn.execute("SELECT role FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if user and user['role'] == 'admin':
            dept = conn.execute("SELECT id, name FROM departments LIMIT 1").fetchone()
            if dept: return dept
        
        raise HTTPException(status_code=403, detail="You are not assigned to lead any department.")
    return dept

@router.get("/hod/stats")
async def get_hod_stats(user_id: str = Header(None, alias="User-ID")):
    if not user_id: raise HTTPException(401, "Missing User-ID")
    
    conn = get_db_connection()
    try:
        dept = get_current_user_dept(conn, user_id)
        dept_id = dept['id']
        dept_name = dept['name']

        # 1. Total Classes
        total_classes = conn.execute("SELECT COUNT(*) FROM classes WHERE dept_id = ?", (dept_id,)).fetchone()[0]

        # 2. Total Students
        # Join students -> classes -> filter by dept_id
        total_students = conn.execute("""
            SELECT COUNT(*) FROM students s
            JOIN classes c ON s.class_id = c.id
            WHERE c.dept_id = ?
        """, (dept_id,)).fetchone()[0]

        # 3. Avg Attendance
        att_avg = conn.execute("""
            SELECT AVG(a.confidence) FROM attendance a
            JOIN classes c ON a.class_id = c.id
            WHERE c.dept_id = ?
        """, (dept_id,)).fetchone()[0] or 0

        # 4. Avg Focus
        focus_avg = conn.execute("""
            SELECT AVG(e.focus_score) FROM engagement e
            JOIN classes c ON e.class_id = c.id
            WHERE c.dept_id = ?
        """, (dept_id,)).fetchone()[0] or 0

        return {
            "dept_name": dept_name,
            "total_classes": total_classes,
            "total_students": total_students,
            "avg_attendance": round(att_avg * 100, 1) if att_avg < 1 else round(att_avg, 1),
            "avg_focus": round(focus_avg, 1)
        }
    finally:
        conn.close()

@router.get("/hod/classes")
async def get_dept_classes(user_id: str = Header(None, alias="User-ID")):
    conn = get_db_connection()
    try:
        dept = get_current_user_dept(conn, user_id)
        
        classes = conn.execute("""
            SELECT c.id, c.name, c.teacher_id, 
                   COUNT(s.student_id) as student_count
            FROM classes c
            LEFT JOIN students s ON c.id = s.class_id
            WHERE c.dept_id = ?
            GROUP BY c.id
        """, (dept['id'],)).fetchall()
        
        return [dict(c) for c in classes]
    finally:
        conn.close()

@router.get("/hod/students")
async def get_dept_students(user_id: str = Header(None, alias="User-ID")):
    conn = get_db_connection()
    try:
        dept = get_current_user_dept(conn, user_id)
        
        students = conn.execute("""
            SELECT s.student_id, s.name, s.class_id,
                   AVG(e.focus_score) as avg_focus
            FROM students s
            JOIN classes c ON s.class_id = c.id
            LEFT JOIN engagement e ON s.student_id = e.student_id
            WHERE c.dept_id = ?
            GROUP BY s.student_id
            ORDER BY avg_focus ASC
            LIMIT 50
        """, (dept['id'],)).fetchall()
        
        return [{
            "student_id": s['student_id'],
            "name": s['name'],
            "class_id": s['class_id'],
            "avg_focus": round(s['avg_focus'] or 0, 1),
            "risk_status": "High" if (s['avg_focus'] or 100) < 50 else "Normal"
        } for s in students]
    finally:
        conn.close()

@router.get("/hod/live")
async def get_live_dept_status(user_id: str = Header(None, alias="User-ID")):
    conn = get_db_connection()
    try:
        dept = get_current_user_dept(conn, user_id)
        
        # Get all classes in department
        classes = conn.execute("SELECT id, name, teacher_id FROM classes WHERE dept_id = ?", (dept['id'],)).fetchall()
        
        live_data = []
        for c in classes:
            # Mock Real-time Data
            students_present = random.randint(20, 60)
            focus = random.randint(40, 95)
            sleep = random.randint(0, 25)
            distraction = 100 - focus - sleep
            if distraction < 0: distraction = 0
            
            has_teacher = True if c['teacher_id'] else False
            
            activity = "Idle"
            if not has_teacher:
                activity = "Free Period / No Teacher"
            elif focus > 80:
                activity = "Active Lecture"
            elif focus > 60:
                activity = "Classwork / Notes"
            elif distraction > 30:
                activity = "High Disturbance"
            elif sleep > 15:
                activity = "Low Energy / Resting"
            
            alerts = []
            if focus < 50: alerts.append("Low Focus")
            if sleep > 20: alerts.append("High Sleeping")
            if not has_teacher: alerts.append("No Teacher")

            # Mock specific student actions for "What is student doing?"
            student_actions = []
            if sleep > 10:
                student_actions.append(f"Student {random.randint(1, 40)}: Sleeping 😴")
            if distraction > 20:
                student_actions.append(f"Student {random.randint(1, 40)}: Talking 🗣️")
                student_actions.append(f"Student {random.randint(1, 40)}: Phone Usage 📱")
            if focus > 80:
                 student_actions.append(f"Student {random.randint(1, 40)}: Highly Engaged ⭐")
            
            # Limit to 2 most relevant
            recent_events = student_actions[:2]

            hours = datetime.now().hour
            # Mock random offline state (10% chance)
            is_active = True
            if random.random() < 0.1:
                is_active = False

            # Mock AR Overlay Data (Student Coordinates & Stats)
            # This simulates detecting 3 random students in the frame
            student_details = []
            if is_active:
                for i in range(3):
                    sid = random.randint(1, 40)
                    # Simulated bounding box positions (top, left)
                    s_top = random.randint(20, 150)
                    s_left = random.randint(20, 250)
                    
                    s_att = random.randint(60, 100)
                    s_behav = "Focused"
                    if s_att < 75: s_behav = "Distracted"
                    if random.random() < 0.2: s_behav = "Sleeping"
                    
                    student_details.append({
                        "id": f"S{sid}",
                        "attendance_pct": s_att,
                        "behavior": s_behav,
                        "top": s_top,
                        "left": s_left
                    })

            live_data.append({
                "class_id": c['id'],
                "name": c['name'],
                "teacher_id": c['teacher_id'] or "Not Assigned",
                "students_present": students_present,
                "focus_pct": focus,
                "sleep_pct": sleep,
                "distraction_pct": distraction,
                "current_activity": activity,
                "alerts": alerts,
                "recent_events": recent_events,
                "student_details": student_details, 
                "is_active": is_active
            })
            
        return live_data
    finally:
        conn.close()
