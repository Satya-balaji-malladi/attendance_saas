from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from database import get_db_connection
from middleware import verify_role

router = APIRouter()

# --- Models ---
class SubjectCreate(BaseModel):
    id: str
    name: str
    class_id: str
    teacher_id: str

class TimetableCreate(BaseModel):
    class_id: str
    day: str
    period: int
    subject_id: str
    teacher_id: str

class MarksCreate(BaseModel):
    student_id: str
    subject_id: str
    exam_title: str
    marks_obtained: float
    max_marks: float

# --- SUBJECTS MANAGER (Admin) ---

@router.post("/admin/subject", dependencies=[Depends(verify_role(["admin"]))])
async def create_subject(subj: SubjectCreate):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO subjects (id, name, class_id, teacher_id) VALUES (?, ?, ?, ?)",
                     (subj.id, subj.name, subj.class_id, subj.teacher_id))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/admin/subjects", dependencies=[Depends(verify_role(["admin"]))])
async def get_all_subjects():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM subjects").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.delete("/admin/subject/{id}", dependencies=[Depends(verify_role(["admin"]))])
async def delete_subject(id: str):
    conn = get_db_connection()
    conn.execute("DELETE FROM subjects WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"success": True}

# --- TIMETABLE BUILDER (Admin) ---

@router.post("/admin/timetable", dependencies=[Depends(verify_role(["admin"]))])
async def add_timetable_entry(entry: TimetableCreate):
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO timetable (class_id, day, period, subject_id, teacher_id)
            VALUES (?, ?, ?, ?, ?)
        """, (entry.class_id, entry.day, entry.period, entry.subject_id, entry.teacher_id))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/admin/timetable/{class_id}")
async def get_timetable(class_id: str):
    conn = get_db_connection()
    # Join with subjects to get names
    rows = conn.execute("""
        SELECT t.*, s.name as subject_name 
        FROM timetable t
        LEFT JOIN subjects s ON t.subject_id = s.id
        WHERE t.class_id = ?
        ORDER BY t.day, t.period
    """, (class_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.delete("/admin/timetable/{id}", dependencies=[Depends(verify_role(["admin"]))])
async def delete_timetable_entry(id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM timetable WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"success": True}

# --- MARKS (unchanged mostly, but need to ensure it works with new schema references if any) ---

@router.post("/academics/marks", dependencies=[Depends(verify_role(["teacher", "admin"]))])
async def add_marks(mk: MarksCreate):
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO marks (student_id, subject_id, exam_title, marks_obtained, max_marks)
            VALUES (?, ?, ?, ?, ?)
        """, (mk.student_id, mk.subject_id, mk.exam_title, mk.marks_obtained, mk.max_marks))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/academics/marks/student/{student_id}")
async def get_student_marks(student_id: str, user: dict = Depends(verify_role(["admin", "teacher", "student", "parent"]))):
    if user["role"] == "student":
        linked = user["linked_student_id"]
        is_self = (user["user_id"] == student_id)
        is_parent_of = (linked == student_id)
        if not (is_self or is_parent_of):
             raise HTTPException(status_code=403, detail="Cannot view other student's marks") 

    conn = get_db_connection()
    rows = conn.execute("""
        SELECT m.*, s.name as subject_name
        FROM marks m
        LEFT JOIN subjects s ON m.subject_id = s.id
        WHERE m.student_id = ?
    """, (student_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
