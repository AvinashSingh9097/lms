from pydantic import BaseModel, ConfigDict


class CourseCreate(BaseModel):
    title: str
    description: str = ""


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    institution_id: int
    instructor_id: int
