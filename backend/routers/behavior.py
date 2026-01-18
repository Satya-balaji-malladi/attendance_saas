from fastapi import APIRouter, File, UploadFile, Depends, HTTPException
from pydantic import BaseModel
import sqlite3
import numpy as np
import cv2
import datetime
from database import get_db_connection
from behavior_utils import BehaviorEngine
import face_utils
from middleware import verify_role

router = APIRouter()
behavior_engine = BehaviorEngine()

@router.post("/analyze-behavior")
async def analyze_behavior(
    student_id: str = None, # Optional: if we know who it is (e.g. from tracking id)
    image: UploadFile = File(...),
    user: dict = Depends(verify_role(["admin", "teacher"]))
):
    try:
        contents = await image.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        # 1. Identify Student if not provided (reuse face recognition)
        # For MVP, let's assume single student in frame for behavior "booth" or simple tracking
        if not student_id:
            # Quick check against known faces
            # In a real classroom, we'd track multiple faces. Here we simplify.
            pass

        # 2. Analyze Behavior
        result = behavior_engine.analyze_frame(image_array=img)
        
        if result:
            # Save to DB if student is identified
            # For now just return the analysis
            return {
                "success": True,
                "data": result
            }
        else:
            return {"success": False, "message": "No face detected"}
            
    except Exception as e:
        print(f"Error analyzing behavior: {e}")
        return {"success": False, "message": str(e)}

@router.post("/record-engagement")
async def record_engagement(
    student_id: str,
    class_id: str,
    focus: int,
    sleep: int,
    distraction: int,
    user: dict = Depends(verify_role(["admin", "teacher"]))
):
    conn = get_db_connection()
    today = datetime.date.today().isoformat()
    now = datetime.datetime.now().isoformat()
    
    conn.execute("""
        INSERT INTO engagement (student_id, class_id, timestamp, date, focus_score, sleep_score, distraction_score)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (student_id, class_id, now, today, focus, sleep, distraction))
    
    conn.commit()
    return {"success": True}

@router.get("/behavior-report/{class_id}/{date}")
async def get_behavior_report(class_id: str, date: str, user: dict = Depends(verify_role(["admin", "hod", "teacher", "student", "parent"]))):
    if user["role"] == "teacher" and user["grade"] and user["grade"] != class_id:
         raise HTTPException(status_code=403, detail="Access denied")

    conn = get_db_connection()
    
    query = """
        SELECT student_id, AVG(focus_score) as avg_focus, AVG(sleep_score) as avg_sleep, AVG(distraction_score) as avg_distraction
        FROM engagement
        WHERE class_id = ? AND date = ?
    """
    params = [class_id, date]

    if user["role"] == "student":
        student_id = user.get("linked_student_id") or user["user_id"]
        query += " AND student_id = ?"
        params.append(student_id)
    elif user["role"] == "parent":
        student_id = user.get("linked_student_id")
        if not student_id: return []
        query += " AND student_id = ?"
        params.append(student_id)

    query += " GROUP BY student_id"
    cursor = conn.execute(query, params)
    
    rows = cursor.fetchall()
    results = [dict(row) for row in rows]
    
    # Enrich with names
    final_data = []
    for r in results:
        student = conn.execute("SELECT name FROM students WHERE student_id = ?", (r['student_id'],)).fetchone()
        if student:
            final_data.append({
                "student_id": r['student_id'],
                "name": student['name'],
                "avg_focus": round(r['avg_focus']),
                "avg_sleep": round(r['avg_sleep']),
                "avg_distraction": round(r['avg_distraction'])
            })
            
    return final_data
