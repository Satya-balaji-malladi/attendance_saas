from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from database import get_db_connection
from middleware import verify_role
import uuid

router = APIRouter()

# --- Admin Models ---
class UserCreate(BaseModel):
    user_id: str
    name: str
    email: str
    password: str
    role: str
    grade: str | None = None
    linked_student_id: str | None = None

class ClassCreate(BaseModel):
    id: str  # 'CSE-A'
    name: str
    dept_id: str
    teacher_id: Optional[str] = None

class DepartmentCreate(BaseModel):
    id: str
    name: str
    head_id: Optional[str] = None

# --- User Management ---

@router.get("/admin/users", dependencies=[Depends(verify_role(["admin", "hod"]))])
async def get_all_users():
    conn = get_db_connection()
    users = conn.execute("SELECT user_id, name, email, role, grade, linked_student_id, password_hash FROM users").fetchall()
    conn.close()
    return [dict(u) for u in users]

@router.post("/admin/users", dependencies=[Depends(verify_role(["admin"]))])
async def create_user(user: UserCreate):
    print(f"DEBUG: create_user start for {user.user_id}")
    conn = get_db_connection()
    try:
        # Check if email exists
        print("DEBUG: Checking existence")
        exists = conn.execute("SELECT 1 FROM users WHERE email = ? OR user_id = ?", (user.email, user.user_id)).fetchone()
        if exists:
            raise HTTPException(status_code=400, detail="User ID or Email already exists")
        
        print("DEBUG: Inserting user")
        conn.execute("""
            INSERT INTO users (user_id, name, email, password_hash, role, grade, linked_student_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user.user_id, user.name, user.email, user.password, user.role, user.grade, user.linked_student_id))
        conn.commit()
    except Exception as e:
        print(f"DEBUG: Error {e}")
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    print("DEBUG: create_user done")
    return {"success": True, "message": f"User {user.name} created."}

@router.delete("/admin/users/{target_user_id}", dependencies=[Depends(verify_role(["admin"]))])
async def delete_user(target_user_id: str):
    conn = get_db_connection()
    try:
        if target_user_id == 'admin':
            raise HTTPException(status_code=400, detail="Cannot delete super admin")
            
        conn.execute("DELETE FROM users WHERE user_id = ?", (target_user_id,))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True, "message": "User deleted"}

# --- Academic Management ---

@router.post("/admin/departments", dependencies=[Depends(verify_role(["admin"]))])
async def create_department(dept: DepartmentCreate):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO departments (id, name, head_id) VALUES (?, ?, ?)", 
                     (dept.id, dept.name, dept.head_id))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/admin/departments", dependencies=[Depends(verify_role(["admin"]))] )
async def get_departments():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM departments").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/admin/classes", dependencies=[Depends(verify_role(["admin"]))])
async def create_class(cls: ClassCreate):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO classes (id, name, dept_id, teacher_id) VALUES (?, ?, ?, ?)",
                     (cls.id, cls.name, cls.dept_id, cls.teacher_id))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

class AssignTeacherRequest(BaseModel):
    class_id: str
    teacher_id: str

class AssignStudentRequest(BaseModel):
    student_id: str
    class_id: str

class LinkParentRequest(BaseModel):
    parent_user_id: str
    student_id: str

@router.post("/admin/assign-teacher", dependencies=[Depends(verify_role(["admin"]))])
async def assign_teacher(req: AssignTeacherRequest):
    conn = get_db_connection()
    try:
        conn.execute("UPDATE classes SET teacher_id = ? WHERE id = ?", (req.teacher_id, req.class_id))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.post("/admin/assign-student", dependencies=[Depends(verify_role(["admin"]))])
async def assign_student(req: AssignStudentRequest):
    conn = get_db_connection()
    try:
        conn.execute("UPDATE students SET class_id = ? WHERE student_id = ?", (req.class_id, req.student_id))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/admin/classes", dependencies=[Depends(verify_role(["admin"]))])
async def get_all_classes():
    conn = get_db_connection()
    classes = conn.execute("SELECT * FROM classes").fetchall()
    conn.close()
    return [dict(c) for c in classes]

# --- Dashboard Stats ---

@router.get("/admin/stats", dependencies=[Depends(verify_role(["admin"]))])
async def get_admin_stats():
    conn = get_db_connection()
    stats = {}
    stats['total_users'] = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    stats['total_students'] = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] # From face registry
    stats['total_classes'] = conn.execute("SELECT COUNT(*) FROM classes").fetchone()[0]
    
    # Check todays attendance %
    # For MVP just mock or simple calc
    today = conn.execute("SELECT date('now')").fetchone()[0]
    attendance_count = conn.execute("SELECT COUNT(*) FROM attendance WHERE date = ?", (today,)).fetchone()[0]
    stats['today_attendance'] = attendance_count
    
    conn.close()
    return stats
