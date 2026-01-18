from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db_connection
from middleware import verify_role
from datetime import datetime
import io
import sys

router = APIRouter()

# --- Models ---
class OpportunityCreate(BaseModel):
    title: str
    company: str
    type: str # Internship/Job
    domain: str
    last_date: str
    link: str

class CodeSubmission(BaseModel):
    problem_id: int
    language: str
    code: str

# --- UTILS: BASIC PYTHON RUNNER (Restricted) ---
def run_python_check(code_str, problem_title):
    # This is a dangerous but cool feature for a demo. 
    # Mocks execution by overriding stdout or checking function return.
    # VERY UNSAFE for production, but okay for this specialized local agent scenario.
    
    # Standard Starter Wrappers
    test_cases = {
        "Sum of Two Numbers": ("solve(2, 3)", 5),
        "Check Palindrome": ("is_palindrome('madam')", True),
        "Hello World": ("greet()", "Hello World") # Logic for print capture needed
    }
    
    if problem_title not in test_cases:
        return True, "Passed (Mock)" # Fallback

    call_str, expected = test_cases[problem_title]
    
    # execution context
    local_scope = {}
    
    try:
        # Capture stdout for print problems
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        exec(code_str, {}, local_scope)
        exec(f"result = {call_str}", {}, local_scope)
        
        sys.stdout = sys.__stdout__ # Reset
        
        result = local_scope.get("result")
        output = captured_output.getvalue().strip()
        
        if problem_title == "Hello World":
            if "Hello World" in output: return True, "Output: Hello World"
            return False, f"Expected 'Hello World', got '{output}'"
            
        if result == expected:
            return True, f"Result: {result} (Correct)"
        else:
            return False, f"Expected {expected}, got {result}"
            
    except Exception as e:
        sys.stdout = sys.__stdout__ # Reset
        return False, str(e)

# --- OPPORTUNITY ROUTES ---

@router.post("/admin/opportunity", dependencies=[Depends(verify_role(["admin"]))])
async def add_opportunity(op: OpportunityCreate):
    conn = get_db_connection()
    try:
        dt = datetime.now().strftime("%Y-%m-%d")
        conn.execute("INSERT INTO opportunities (title, company, type, domain, last_date, link, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (op.title, op.company, op.type, op.domain, op.last_date, op.link, dt))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))
    conn.close()
    return {"success": True}

@router.get("/student/opportunities", dependencies=[Depends(verify_role(["student"]))])
async def get_opportunities():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM opportunities ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- PRACTICE ROUTES ---

@router.get("/student/practice-problems", dependencies=[Depends(verify_role(["student"]))])
async def get_problems():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM coding_problems").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/student/submit-code", dependencies=[Depends(verify_role(["student"]))])
async def submit_code(sub: CodeSubmission, user: dict = Depends(verify_role(["student"]))):
    student_id = user["linked_student_id"] or user["user_id"]
    conn = get_db_connection()
    
    # 1. Fetch Problem
    prob = conn.execute("SELECT title, difficulty FROM coding_problems WHERE id = ?", (sub.problem_id,)).fetchone()
    if not prob:
        conn.close()
        raise HTTPException(status_code=404, detail="Problem not found")
        
    title = prob[0]
    
    # 2. Run Check (Mock or Simple Exec)
    passed, msg = False, "Error"
    if sub.language.lower() == "python":
        passed, msg = run_python_check(sub.code, title)
    else:
        # Auto-pass others for MVP
        passed, msg = True, "Submitted (No Runner for this lang)"
        
    status = "Passed" if passed else "Failed"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 3. Save Submission
    conn.execute("INSERT INTO code_submissions (student_id, problem_id, language, code, status, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                 (student_id, sub.problem_id, sub.language, sub.code, status, timestamp))
    conn.commit()
    conn.close()
    
    return {"success": passed, "message": msg, "score": 100 if passed else 0}
