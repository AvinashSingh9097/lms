from app.common.exceptions import ConflictError, NotFoundError
from app.modules.courses.repository import CourseRepository
from app.modules.enrollments.models import Enrollment
from app.modules.enrollments.repository import EnrollmentRepository
from app.modules.users.models import User


class EnrollmentService:
    def __init__(self, repo: EnrollmentRepository, course_repo: CourseRepository):
        self.repo = repo
        self.course_repo = course_repo

    def enroll(self, course_id: int, student: User) -> Enrollment:
        if not self.course_repo.get(course_id):
            raise NotFoundError("Course not found")
        if self.repo.get_for_student_and_course(student.id, course_id):
            raise ConflictError("Already enrolled in this course")

        return self.repo.create(student_id=student.id, course_id=course_id)

    def require_enrollment(self, student_id: int, course_id: int) -> Enrollment:
        enrollment = self.repo.get_for_student_and_course(student_id, course_id)
        if not enrollment:
            raise NotFoundError("You must be enrolled in this course first")
        return enrollment

    def list_for_student(self, student_id: int):
        return self.repo.list(student_id=student_id)
