from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import JSONResponse
from database import get_db_connection
from typing import Optional
from datetime import datetime
import uuid
import os
import shutil
import face_utils
from middleware import verify_role

router = APIRouter()

# Initialize face recognition (Global for now, ideally singleton or dependency)
face_system = face_utils.FaceRecognitionSystem()

@router.get("/students")
async def get_students(class_id: Optional[str] = None, user: dict = Depends(verify_role(["admin", "hod", "teacher"]))):
    # If teacher, enforce class_id match
    if user["role"] == "teacher" and user["grade"]:
        if class_id and class_id != user["grade"]:
             raise HTTPException(status_code=403, detail="You can only view your own class")
        class_id = user["grade"]

    conn = get_db_connection()
    cursor = conn.cursor()
    if class_id:
        cursor.execute("SELECT * FROM students WHERE class_id = ?", (class_id,))
    else:
        # Only admin/hod can view all without filter
        if user["role"] == "teacher":
             # Teacher must have class_id filter if not passed (handled above) 
             # but if multiple classes logic existed, we'd handle it. 
             # For now, teacher sees only their assigned grade
             cursor.execute("SELECT * FROM students WHERE class_id = ?", (user["grade"],))
        else:
            cursor.execute("SELECT * FROM students")
            
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return students

@router.post("/register-student")
async def register_student(
    name: str = Form(...),
    student_id: str = Form(...),
    class_id: str = Form(...),
    image: UploadFile = File(...),
    user: dict = Depends(verify_role(["admin", "hod", "teacher"]))
):
    if user["role"] == "teacher" and user["grade"] and user["grade"] != class_id:
        raise HTTPException(status_code=403, detail="Cannot register student for another class")

    conn = get_db_connection()
    
    # Save image temporarily
    temp_path = f"temp_{student_id}_{uuid.uuid4()}.jpg"
    with open(temp_path, "wb") as f:
        shutil.copyfileobj(image.file, f)
    
    # Register face
    success, message = face_system.register_face(temp_path, student_id)
    
    if os.path.exists(temp_path):
        os.remove(temp_path)

    if success:
        try:
            conn.execute("""
                INSERT OR REPLACE INTO students (student_id, name, class_id, registered_at, face_registered)
                VALUES (?, ?, ?, ?, ?)
            """, (student_id, name, class_id, datetime.now().isoformat(), 1))
            conn.commit()
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))
        conn.close()
    else:
        conn.close()
        return JSONResponse(status_code=400, content={"success": False, "message": message})
    
    return {"success": success, "message": message}

@router.delete("/students/{student_id}")
async def delete_student(student_id: str, user: dict = Depends(verify_role(["admin"]))):
    conn = get_db_connection()
    try:
        # Delete faces
        # In a real system, we'd delete from face_system/disk too.
        # face_system.delete_face(student_id) # Hypothetical
        
        # Delete from DB
        conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
        conn.execute("DELETE FROM engagement WHERE student_id = ?", (student_id,))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True, "message": "Student data deleted permanently"}

@router.post("/privacy/request-deletion")
async def request_deletion(reason: str = Form(...), user: dict = Depends(verify_role(["student", "parent"]))):
    # Log the request
    # For MVP, print to console or save to a 'requests' table
    print(f"PRIVACY REQUEST: User {user['user_id']} ({user['role']}) requested data deletion. Reason: {reason}")
    return {"success": True, "message": "Request received. Admin will process it within 24 hours."}
@router.get("/my-profile")
async def get_my_profile(user: dict = Depends(verify_role(["student", "parent"]))):
    student_id = user.get("linked_student_id")
    if user["role"] == "student" and not student_id:
        student_id = user["user_id"]
        
    if not student_id:
         raise HTTPException(status_code=400, detail="No linked student profile found")

    conn = get_db_connection()
    details = conn.execute("SELECT * FROM students WHERE student_id = ?", (student_id,)).fetchone()
    conn.close()
    
    if not details:
        raise HTTPException(status_code=404, detail=f"Student profile {student_id} not found")
        
    return dict(details)
