from typing import Optional

from app.common.base_repository import SQLAlchemyRepository
from app.modules.enrollments.models import Enrollment


class EnrollmentRepository(SQLAlchemyRepository[Enrollment]):
    model = Enrollment

    def get_for_student_and_course(self, student_id: int, course_id: int) -> Optional[Enrollment]:
        return (
            self.db.query(Enrollment)
            .filter(Enrollment.student_id == student_id, Enrollment.course_id == course_id)
            .first()
        )
