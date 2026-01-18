from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from database import get_db_connection
import cv2
import numpy as np
import face_utils
from datetime import datetime, date
from middleware import verify_role

router = APIRouter()

# Initialize face recognition
face_system = face_utils.FaceRecognitionSystem()

def _get_student_name(conn, student_id):
    cur = conn.cursor()
    cur.execute("SELECT name FROM students WHERE student_id = ?", (student_id,))
    row = cur.fetchone()
    return row['name'] if row else "Unknown"

@router.post("/mark-attendance")
async def mark_attendance(
    class_id: str = Form(...),
    image: UploadFile = File(...),
    user: dict = Depends(verify_role(["admin", "teacher"]))
):
    if user["role"] == "teacher" and user["grade"] and user["grade"] != class_id:
        raise HTTPException(status_code=403, detail="Cannot mark attendance for another class")

    if not image:
        raise HTTPException(status_code=400, detail="No image provided")
    
    contents = await image.read()
    nparr = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if frame is None:
         raise HTTPException(status_code=400, detail="Invalid image")

    recognized = face_system.recognize_from_camera(frame)
    attendance_records = []
    current_time = datetime.now().isoformat()
    today_date = date.today().isoformat()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    for student in recognized:
        student_id = student["student_id"]
        confidence = student["confidence"]
        
        cursor.execute("SELECT id FROM attendance WHERE student_id = ? AND date = ?", (student_id, today_date))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO attendance (student_id, class_id, timestamp, date, confidence, marked_by)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (student_id, class_id, current_time, today_date, confidence, f"{user['role']}:{user['user_id']}"))
            attendance_records.append({
                'student_id': student_id, 
                'name': _get_student_name(conn, student_id),
                'confidence': confidence, 
                'timestamp': current_time, 
                'status': 'marked'
            })
        else:
            attendance_records.append({
                'student_id': student_id,
                'name': _get_student_name(conn, student_id),
                'confidence': confidence,
                'timestamp': current_time,
                'status': 'already_marked'
            })

    conn.commit()
    conn.close()
    
    return {
        "success": True,
        "recognized_count": len(recognized),
        "attendance": attendance_records
    }

@router.get("/attendance/{class_id}/{date_str}")
async def get_attendance(class_id: str, date_str: str, user: dict = Depends(verify_role(["admin", "hod", "teacher", "student", "parent"]))):
    # Enforce class access
    if user["role"] == "teacher" and user["grade"] and user["grade"] != class_id:
        raise HTTPException(status_code=403, detail="Access denied to this class")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT a.*, s.name 
        FROM attendance a
        LEFT JOIN students s ON a.student_id = s.student_id
        WHERE a.class_id = ? AND a.date = ?
    """
    params = [class_id, date_str]

    # Filters for Student/Parent
    if user["role"] == "student":
        # Student can only see their own attendance
        # Assuming user["user_id"] maps to student_id or linked_student_id logic.
        # Ideally user schema should have linked_student_id populated for student role too if distinct.
        # For simplicity, assuming user_id IS student_id OR linked_student_id is set.
        student_id = user.get("linked_student_id") or user["user_id"] 
        query += " AND a.student_id = ?"
        params.append(student_id)
    
    elif user["role"] == "parent":
        student_id = user.get("linked_student_id")
        if not student_id:
            conn.close()
            return [] # No linked child
        query += " AND a.student_id = ?"
        params.append(student_id)

    cursor.execute(query, params)
    
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return results
@router.get("/my-attendance")
async def get_my_attendance(user: dict = Depends(verify_role(["student", "parent"]))):
    student_id = user.get("linked_student_id")
    if user["role"] == "student" and not student_id:
        student_id = user["user_id"] # Fallback if direct mapping
    
    if not student_id:
        raise HTTPException(status_code=400, detail="No linked student profile found")

    conn = get_db_connection()
    # Get last 30 days
    query = """
        SELECT a.date, a.timestamp, a.class_id, a.confidence, s.name
        FROM attendance a
        JOIN students s ON a.student_id = s.student_id
        WHERE a.student_id = ?
        ORDER BY a.date DESC
        LIMIT 30
    """
    txn = conn.execute(query, (student_id,)).fetchall()
    conn.close()
    return [dict(row) for row in txn]
