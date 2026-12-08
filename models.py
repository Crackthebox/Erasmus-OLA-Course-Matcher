from sqlalchemy import Column, Integer, String, Text
from database import Base

class Courses(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    university= Column(String(30), nullable=False)
    description= Column(Text, nullable=False)
    learning_outcomes= Column(Text, nullable=False)
    ects=Column(Integer, nullable=False)
    semester=Column(String(10), nullable=False)
    level=Column(String(10), nullable=False)
