from typing import Optional

from pydantic import BaseModel, ConfigDict


class AssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    description: str
    file_url: Optional[str]
