from app.common.exceptions import ValidationError
from app.modules.courses.models import Course
from app.modules.courses.repository import CourseRepository
from app.modules.courses.schemas import CourseCreate
from app.modules.users.models import User


class CourseService:
    def __init__(self, repo: CourseRepository):
        self.repo = repo

    def create(self, data: CourseCreate, instructor: User) -> Course:
        if not instructor.institution_id:
            raise ValidationError("You must belong to an institution to create a course")

        return self.repo.create(
            title=data.title,
            description=data.description,
            institution_id=instructor.institution_id,
            instructor_id=instructor.id,
        )

    def list_all(self):
        return self.repo.list()

    def list_for_institution(self, institution_id: int):
        return self.repo.list(institution_id=institution_id)
