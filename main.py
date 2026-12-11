from fastapi import FastAPI, Depends, HTTPException, Response, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Optional
from database import engine, Base, get_db
from schemas import CourseCreate, CourseResponse
import models
import csv
import io
from pydantic import ValidationError

Base.metadata.create_all(bind=engine)

app = FastAPI(title="CourseMatch API")


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "CourseMatch API is running"}


@app.post("/courses", response_model=CourseResponse, status_code=201)
def create_course(course: CourseCreate, db: Session = Depends(get_db)):
    db_course = models.Course(**course.model_dump())
    db.add(db_course)
    db.commit()
    db.refresh(db_course)
    return db_course


@app.get("/courses", response_model=list[CourseResponse])
def get_courses(university: Optional[str] = None, db: Session = Depends(get_db)):
    stmt = select(models.Course)
    if university:
        stmt = stmt.where(models.Course.university == university)
    return db.scalars(stmt).all()


@app.delete("/courses/{course_id}", status_code=204)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    db_course = db.get(models.Course, course_id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")
    db.delete(db_course)
    db.commit()
    return Response(status_code=204)


@app.post("/courses/import", status_code=201)
def import_courses(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Not the correct file extension")

    contents = file.file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(contents))

    created_count = 0
    skipped_count = 0

    existing_rows = db.execute(
        select(
            models.Course.name,
            models.Course.university,
            models.Course.semester,
            models.Course.level,
        )
    ).all()

    seenset = {
        (
            name.strip().lower(),
            university.strip().lower(),
            semester.strip().lower(),
            level.strip().lower(),
        )
        for name, university, semester, level in existing_rows
    }

    for row_num, row in enumerate(reader, start=2):
        try:
            validated = CourseCreate(**row)
            key = (
                validated.name.strip().lower(),
                validated.university.strip().lower(),
                validated.semester.strip().lower(),
                validated.level.strip().lower(),
            )
            if key in seenset:
                skipped_count += 1
                continue

            db_course = models.Course(**validated.model_dump())
            db.add(db_course)
            seenset.add(key)
            created_count += 1

        except ValidationError as e:
            db.rollback()
            raise HTTPException(
                status_code=422,
                detail=f"Row {row_num} validation error: {e.errors()}",
            )

    db.commit()
    return {
        "message": f"Successfully imported {created_count} courses and skipped {skipped_count} courses"
    }