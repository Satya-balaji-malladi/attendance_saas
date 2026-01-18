from pydantic import BaseModel

class StudentBase(BaseModel):
    name: str
    student_id: str
    class_id: str

class TeacherRegister(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str
    role: str

class UserRegister(BaseModel):
    user_id: str
    name: str
    email: str
    password: str
    role: str
    grade: str | None = None
    linked_student_id: str | None = None

class UserResponse(BaseModel):
    user_id: str
    name: str
    email: str
    role: str
    grade: str | None = None
    linked_student_id: str | None = None
