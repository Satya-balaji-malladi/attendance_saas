from fastapi import HTTPException, Header, Depends
from database import get_db_connection

async def verify_user(user_id: str = Header(None)):
    if not user_id:
        raise HTTPException(status_code=401, detail="Missing User-ID header")
    
    print(f"DEBUG: verify_user check {user_id}")
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    finally:
        conn.close()
        print("DEBUG: verify_user connection closed")
    
    if not user:
        print("DEBUG: User not found in DB")
        raise HTTPException(status_code=401, detail="Invalid User-ID")
    
    return user

def verify_role(required_roles: list[str]):
    async def role_checker(user: dict = Depends(verify_user)):
        if user["role"] not in required_roles and "admin" != user["role"]: # Admin always has access
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return role_checker
