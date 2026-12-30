from pydantic import BaseModel, Field
from typing import Literal, Optional

class CourseCreate(BaseModel):
    name: str=Field(...,min_length=3)
    university: str=Field(..., min_length=3)
    description: str
    learning_outcomes: str
    ects: int=Field(...,gt=0,le=30)
    semester: Literal["Winter","Summer","Both"]
    level: Literal["Bachelor", "Master"]

class CourseResponse(CourseCreate):
    id: int

    class Config:
        from_attributes = True  # Lets Pydantic read data directly from SQLAlchemy database objects

class MatchRequest(BaseModel):
    home_course_id: int
    target_university: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)


class ScoreBreakdown(BaseModel):
    content: float
    outcomes: float
    ects: float
    level: float


class MatchResultItem(BaseModel):
    host_course: CourseResponse
    total_score: float
    breakdown: ScoreBreakdown
    explanation: list[str]


class MatchResponse(BaseModel):
    home_course: CourseResponse
    matches: list[MatchResultItem]
    disclaimer: str

