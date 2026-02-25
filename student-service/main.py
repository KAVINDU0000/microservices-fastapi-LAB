from fastapi import FastAPI, HTTPException
from models import Student, StudentCreate, StudentUpdate
from service import StudentService
from typing import List

app = FastAPI()

student_service = StudentService()

@app.get("/")
def root():
    return {"message":"Student service running"}

@app.get("/api/students", response_model=List[Student])
def get_all():
    return student_service.get_all()

@app.get("/api/students/{student_id}", response_model=Student)
def get_one(student_id:int):
    student = student_service.get_by_id(student_id)
    if not student:
        raise HTTPException(status_code=404)
    return student

@app.post("/api/students", response_model=Student)
def create(student:StudentCreate):
    return student_service.create(student)

@app.put("/api/students/{student_id}", response_model=Student)
def update(student_id:int, student:StudentUpdate):
    return student_service.update(student_id, student)

@app.delete("/api/students/{student_id}")
def delete(student_id:int):
    return student_service.delete(student_id)