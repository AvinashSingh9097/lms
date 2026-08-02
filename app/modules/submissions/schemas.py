from typing import Optional

from pydantic import BaseModel, ConfigDict


class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assignment_id: int
    student_id: int
    file_url: str
    grade: Optional[float]
    feedback: Optional[str]


class GradeIn(BaseModel):
    grade: float
    feedback: Optional[str] = None
