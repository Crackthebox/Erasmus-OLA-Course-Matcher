from fastapi import FastAPI, Depends, HTTPException, Response, UploadFile, File, Query
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Optional
from database import engine, Base, get_db
from schemas import CourseCreate, CourseResponse, MatchResponse, MatchRequest
import models
import csv
import io
from pydantic import ValidationError
from matcher import rank_matches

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

def _course_to_dict(course: models.Course) -> dict:
    return {
        "id": course.id,
        "name": course.name,
        "university": course.university,
        "description": course.description,
        "learning_outcomes": course.learning_outcomes,
        "ects": course.ects,
        "semester": course.semester,
        "level": course.level,
    }

@app.post("/match", response_model=MatchResponse)
def match_courses(request: MatchRequest, db: Session = Depends(get_db)):
    home_course = db.get(models.Course, request.home_course_id)
    if not home_course:
        raise HTTPException(status_code=404, detail="Home course not found")

    query = db.query(models.Course).filter(models.Course.id != home_course.id)
    if request.target_university:
        query = query.filter(models.Course.university == request.target_university)
    else:
        query = query.filter(models.Course.university != home_course.university)

    host_courses = query.all()

    ranked = rank_matches(
        _course_to_dict(home_course),
        [_course_to_dict(c) for c in host_courses],
        top_k=request.top_k,
    )

    return MatchResponse(
        home_course=home_course,
        matches=ranked,
        disclaimer="Experimental similarity indicator only; does not guarantee official university approval.",
    )

DISCLAIMER_TEXT = (
    "Experimental similarity indicator only; does not guarantee official university approval."
)


def _get_ranked_matches(
    home_course_id: int,
    target_university: Optional[str],
    top_k: int,
    db: Session,
) -> tuple[models.Course, list[dict]]:
    home_course = db.get(models.Course, home_course_id)
    if not home_course:
        raise HTTPException(status_code=404, detail="Home course not found")

    query = db.query(models.Course).filter(models.Course.id != home_course.id)
    if target_university:
        query = query.filter(models.Course.university == target_university)
    else:
        query = query.filter(models.Course.university != home_course.university)

    host_courses = query.all()
    ranked = rank_matches(
        _course_to_dict(home_course),
        [_course_to_dict(c) for c in host_courses],
        top_k=top_k,
    )
    return home_course, ranked


@app.get("/export")
def export_matches(
    home_course_id: int,
    target_university: Optional[str] = None,
    top_k: int = Query(default=5, ge=1, le=20),
    format: str = Query(default="markdown"),
    db: Session = Depends(get_db),
):
    fmt = format.strip().lower()
    if fmt not in ("markdown", "csv"):
        raise HTTPException(status_code=400, detail="Format must be 'markdown' or 'csv'")

    home_course, ranked = _get_ranked_matches(home_course_id, target_university, top_k, db)
    safe_name = "".join(c if c.isalnum() else "_" for c in home_course.name).strip("_").lower()

    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([
            "Home Course",
            "Home University",
            "Home ECTS",
            "Suggested Host Course",
            "Host University",
            "Host ECTS",
            "Match Score (%)",
            "Content (%)",
            "Outcomes (%)",
            "ECTS (%)",
            "Level (%)",
            "Explanation",
            "Disclaimer",
        ])
        for item in ranked:
            host = item["host_course"]
            bd = item["breakdown"]
            writer.writerow([
                home_course.name,
                home_course.university,
                home_course.ects,
                host["name"],
                host["university"],
                host["ects"],
                round(item["total_score"] * 100, 1),
                round(bd["content"] * 100, 1),
                round(bd["outcomes"] * 100, 1),
                round(bd["ects"] * 100, 1),
                round(bd["level"] * 100, 1),
                " | ".join(item["explanation"]),
                DISCLAIMER_TEXT,
            ])

        return Response(
            content=buffer.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="learning_agreement_{safe_name}.csv"'
            },
        )

    lines = [
        f"# Erasmus Learning Agreement Course Match: {home_course.name}",
        "",
        f"- **Home University:** {home_course.university}",
        f"- **Home ECTS:** {home_course.ects}",
        f"- **Level / Semester:** {home_course.level} ({home_course.semester})",
        "",
        "| Rank | Host Course | Host University | ECTS | Total Score | Breakdown (C / O / E / L) | Notes |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :--- |",
    ]
    for idx, item in enumerate(ranked, start=1):
        host = item["host_course"]
        bd = item["breakdown"]
        breakdown_str = (
            f"{round(bd['content']*100)}% / {round(bd['outcomes']*100)}% / "
            f"{round(bd['ects']*100)}% / {round(bd['level']*100)}%"
        )
        notes = "; ".join(item["explanation"])
        lines.append(
            f"| {idx} | {host['name']} | {host['university']} | {host['ects']} | "
            f"**{round(item['total_score'] * 100, 1)}%** | {breakdown_str} | {notes} |"
        )

    lines.extend(["", f"> **Disclaimer:** {DISCLAIMER_TEXT}"])

    return Response(
        content="\n".join(lines),
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="learning_agreement_{safe_name}.md"'
        },
    )