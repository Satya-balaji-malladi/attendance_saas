from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db_connection
from middleware import verify_role
from datetime import datetime

router = APIRouter()

class NoticeCreate(BaseModel):
    title: str
    message: str
    target: str = "all" 

@router.post("/admin/notice", dependencies=[Depends(verify_role(["admin"]))])
async def create_notice(notice: NoticeCreate):
    conn = get_db_connection()
    try:
        date_str = datetime.now().strftime("%Y-%m-%d")
        conn.execute("INSERT INTO notices (title, message, target, created_at) VALUES (?, ?, ?, ?)",
                     (notice.title, notice.message, notice.target, date_str))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/admin/notices")
async def get_all_notices():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM notices ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.delete("/admin/notice/{id}", dependencies=[Depends(verify_role(["admin"]))])
async def delete_notice(id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM notices WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"success": True}

# Public/Student View (Mapped to new schema)
@router.get("/communication/notices")
async def get_notices_public(audience: str = "all"):
    conn = get_db_connection()
    query = "SELECT * FROM notices WHERE target = 'all'"
    if audience != 'all':
        query += f" OR target = '{audience}'"
    
    query += " ORDER BY id DESC LIMIT 20"
    
    rows = conn.execute(query).fetchall()
    conn.close()
    
    # Map back to old key names if frontend expects them, or update frontend?
    # Frontend expects: date, title, content, posted_by
    # Schema has: created_at, title, message
    # Let's map it here to avoid breaking student portal immediately
    result = []
    for r in rows:
        d = dict(r)
        result.append({
            "id": d["id"],
            "title": d["title"],
            "content": d["message"], # Map message -> content
            "date": d["created_at"], # Map created_at -> date
            "posted_by": "Admin",
            "audience": d["target"]
        })
    return result
