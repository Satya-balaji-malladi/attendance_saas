from fastapi import APIRouter, HTTPException, Header, Query
from fastapi.responses import FileResponse, StreamingResponse
from database import get_db_connection
import pandas as pd
import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

router = APIRouter()

def check_report_access(conn, user_id, class_id):
    """
    Enforce RBAC for reports.
    Returns: 'all' (full class), 'self' (filter by student_id), or Raises HTTPException
    """
    user = conn.execute("SELECT role, linked_student_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if not user:
        raise HTTPException(401, "Invalid User")
    
    role = user['role']
    
    if role == 'admin' or role == 'principal':
        return 'all'
    
    if role == 'hod':
        # Check if class is in HOD's dept
        dept = conn.execute("SELECT id FROM departments WHERE head_id = ?", (user_id,)).fetchone()
        if not dept: raise HTTPException(403, "You are not an HOD")
        
        cls = conn.execute("SELECT dept_id FROM classes WHERE id = ?", (class_id,)).fetchone()
        if not cls or cls['dept_id'] != dept['id']:
            raise HTTPException(403, "Access Denied: Class not in your department")
        return 'all'

    if role == 'teacher':
        # Check if teacher is assigned to this class
        cls = conn.execute("SELECT teacher_id FROM classes WHERE id = ?", (class_id,)).fetchone()
        if not cls or cls['teacher_id'] != user_id:
            raise HTTPException(403, "Access Denied: You are not the teacher of this class")
        return 'all'
    
    if role == 'student':
        # Verify student belongs to class
        stu = conn.execute("SELECT class_id, student_id FROM students WHERE student_id = ? AND class_id = ?", 
                           (user['linked_student_id'] or user_id, class_id)).fetchone() # Assuming user_id might match student_id or linked
        if not stu:
             # Try mapping user_id to student table directly if linked_student_id is null
             stu = conn.execute("SELECT class_id FROM students WHERE student_id = ? AND class_id = ?", (user_id, class_id)).fetchone()
        
        if not stu:
            raise HTTPException(403, "Access Denied: You are not in this class")
        return 'self' # Restricted mode

    if role == 'parent':
        # Similar to student, check linked child
        if not user['linked_student_id']: raise HTTPException(403, "No child linked")
        stu = conn.execute("SELECT class_id FROM students WHERE student_id = ? AND class_id = ?", (user['linked_student_id'], class_id)).fetchone()
        if not stu:  raise HTTPException(403, "Access Denied: Child not in this class")
        return 'self'

    raise HTTPException(403, "Role not authorized")


@router.get("/reports/attendance/excel")
async def export_attendance_excel(
    class_id: str, 
    date: str = Query(..., description="YYYY-MM-DD"), # required
    user_id: str = Header(..., alias="User-ID")
):
    conn = get_db_connection()
    try:
        access_mode = check_report_access(conn, user_id, class_id)
        if access_mode == 'self':
            raise HTTPException(403, "Students/Parents can only download PDF reports.")

        # Query Data
        query = """
            SELECT s.student_id, s.name, s.class_id, a.date, a.timestamp as entry_time,
                   CASE WHEN a.id IS NOT NULL THEN 'Present' ELSE 'Absent' END as status
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id AND a.date = ?
            WHERE s.class_id = ?
        """
        df = pd.read_sql_query(query, conn, params=(date, class_id))
        
        # Filtering for 'self' mode not needed here due to exception above, but good for future.
        
        # Generate Excel
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Attendance')
        
        output.seek(0)
        filename = f"attendance_{class_id}_{date}.xlsx"
        
        # Start response
        headers = {'Content-Disposition': f'attachment; filename="{filename}"'}
        return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            
    finally:
        conn.close()

@router.get("/reports/attendance/pdf")
async def export_attendance_pdf(
    class_id: str, 
    date: str,
    user_id: str = Header(..., alias="User-ID")
):
    conn = get_db_connection()
    try:
        access_mode = check_report_access(conn, user_id, class_id)
        
        # Query
        query = """
            SELECT s.student_id, s.name, s.class_id, a.date, a.timestamp,
                   CASE WHEN a.id IS NOT NULL THEN 'Present' ELSE 'Absent' END as status
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id AND a.date = ?
            WHERE s.class_id = ?
        """
        rows = conn.execute(query, (date, class_id)).fetchall()
        data = [dict(r) for r in rows]

        # Filter for Self
        if access_mode == 'self':
            # Get linked student id
            user = conn.execute("SELECT linked_student_id, role, user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
            target_id = user['linked_student_id'] if user['linked_student_id'] else user['user_id']
            # Also try matching simply if user_id is the student_id
            data = [d for d in data if d['student_id'] == target_id]
            if not data: raise HTTPException(404, "No data found for you.")

        # Generate PDF using ReportLab
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        
        styles = getSampleStyleSheet()
        elements.append(Paragraph(f"Attendance Report: {class_id}", styles['Title']))
        elements.append(Paragraph(f"Date: {date}", styles['Normal']))
        elements.append(Spacer(1, 12))
        
        # Table Data
        table_data = [['ID', 'Name', 'Time', 'Status']]
        for d in data:
            entry_time = d['timestamp'].split('T')[1].split('.')[0] if d['timestamp'] else '-'
            table_data.append([d['student_id'], d['name'], entry_time, d['status']])
            
        t = Table(table_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t)
        
        doc.build(elements)
        buffer.seek(0)
        
        filename = f"attendance_{class_id}_{date}.pdf"
        return StreamingResponse(buffer, media_type='application/pdf', headers={'Content-Disposition': f'attachment; filename="{filename}"'})

    finally:
        conn.close()

# --- BEHAVIOR REPORTS ---

@router.get("/reports/behavior/excel")
async def export_behavior_excel(class_id: str, date: str, user_id: str = Header(..., alias="User-ID")):
    conn = get_db_connection()
    try:
        access_mode = check_report_access(conn, user_id, class_id)
        if access_mode == 'self': raise HTTPException(403, "Students/Parents can only download PDF reports.")

        query = """
            SELECT s.name, e.focus_score, e.sleep_score, e.distraction_score,
                   (e.focus_score - e.sleep_score) as engagement_score
            FROM students s
            JOIN engagement e ON s.student_id = e.student_id
            WHERE s.class_id = ? AND e.date = ?
        """
        df = pd.read_sql_query(query, conn, params=(class_id, date))
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False)
        output.seek(0)
        
        filename = f"behavior_{class_id}_{date}.xlsx"
        return StreamingResponse(output, headers={'Content-Disposition': f'attachment; filename="{filename}"'}, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    finally:
        conn.close()

@router.get("/reports/behavior/pdf")
async def export_behavior_pdf(class_id: str, date: str, user_id: str = Header(..., alias="User-ID")):
    conn = get_db_connection()
    try:
        access_mode = check_report_access(conn, user_id, class_id)
        
        query = """
            SELECT s.student_id, s.name, e.focus_score, e.sleep_score, e.distraction_score
            FROM students s
            JOIN engagement e ON s.student_id = e.student_id
            WHERE s.class_id = ? AND e.date = ?
        """
        rows = conn.execute(query, (class_id, date)).fetchall()
        data = [dict(r) for r in rows]
        
        if access_mode == 'self':
            user = conn.execute("SELECT linked_student_id, role, user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
            target_id = user['linked_student_id'] if user['linked_student_id'] else user['user_id']
            data = [d for d in data if d['student_id'] == target_id]
            if not data: raise HTTPException(404, "No behavior data found.")

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        elements.append(Paragraph(f"Behavior Analysis: {class_id}", styles['Title']))
        elements.append(Paragraph(f"Date: {date}", styles['Normal']))
        elements.append(Spacer(1, 12))
        
        table_data = [['Name', 'Focus %', 'Sleep %', 'Distraction %']]
        for d in data:
            table_data.append([d['name'], d['focus_score'], d['sleep_score'], d['distraction_score']])
            
        t = Table(table_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t)
        
        doc.build(elements)
        buffer.seek(0)
        filename = f"behavior_{class_id}_{date}.pdf"
        return StreamingResponse(buffer, media_type='application/pdf', headers={'Content-Disposition': f'attachment; filename="{filename}"'})

    finally:
        conn.close()
