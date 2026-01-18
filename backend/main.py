from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from datetime import datetime
import os
import database
from routers import auth, admin, students, attendance, behavior, communication, student_analytics, academics, career, hod, reports

# --- CONFIGURATION ---
DB_NAME = "attendance_v2.db"

app = FastAPI(title="Attendance SaaS API (Refactored)")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix="/api", tags=["Auth"])
app.include_router(admin.router, prefix="/api", tags=["Admin"])
app.include_router(students.router, prefix="/api", tags=["Students"])
app.include_router(attendance.router, prefix="/api", tags=["Attendance"])
app.include_router(behavior.router, prefix="/api", tags=["Behavior"])
app.include_router(hod.router, prefix="/api", tags=["HOD"])
app.include_router(reports.router, prefix="/api", tags=["Reports"])
app.include_router(student_analytics.router)
app.include_router(academics.router)
app.include_router(career.router, prefix="/api", tags=["Academics"])
app.include_router(communication.router, prefix="/api", tags=["Communication"])

@app.get("/health")
def health_check():
    return {"status": "healthy", "database": "sqlite", "timestamp": datetime.now().isoformat()}

# --- SERVE FRONTEND ---
# Serve from the root frontend directory (../frontend relative to backend/) or local frontend if moved
if os.path.exists("../frontend"):
    app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")
elif os.path.exists("frontend"):
    app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    # Init DB
    if not os.path.exists(DB_NAME):
        database.init_db()
    uvicorn.run(app, host="0.0.0.0", port=8000)