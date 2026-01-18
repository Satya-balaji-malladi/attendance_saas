from fastapi import APIRouter, HTTPException, Depends
from models import UserRegister, UserLogin, UserResponse
from database import get_db_connection
import uuid

router = APIRouter()

@router.post("/auth/login", response_model=UserResponse)
async def login(user: UserLogin):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ? AND password_hash = ?", (user.email, user.password))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Role Enforcement
    if user.role != row["role"]:
         raise HTTPException(status_code=403, detail=f"Access Denied: You are not a {user.role}")

    return {
        "user_id": row["user_id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "grade": row["grade"],
        "linked_student_id": row["linked_student_id"]
    }

@router.post("/auth/register", response_model=UserResponse)
async def register(user: UserRegister):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Check if email or user_id exists
        cursor.execute("SELECT id FROM users WHERE email = ? OR user_id = ?", (user.email, user.user_id))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="User with this email or ID already exists")

        cursor.execute("""
            INSERT INTO users (user_id, name, email, password_hash, role, grade, linked_student_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user.user_id, user.name, user.email, user.password, user.role, user.grade, user.linked_student_id))
        
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    
    conn.close()
    
    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "grade": user.grade,
        "linked_student_id": user.linked_student_id
    }
