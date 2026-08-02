from app.common.base_repository import SQLAlchemyRepository
from app.modules.courses.models import Course


class CourseRepository(SQLAlchemyRepository[Course]):
    model = Course
