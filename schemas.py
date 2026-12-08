from pydantic import BaseModel, Field
from typing import Literal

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


