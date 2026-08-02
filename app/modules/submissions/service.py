from fastapi import UploadFile

from app.common.exceptions import NotFoundError, PermissionDeniedError
from app.modules.assignments.repository import AssignmentRepository
from app.modules.courses.repository import CourseRepository
from app.modules.enrollments.service import EnrollmentService
from app.modules.submissions.models import Submission
from app.modules.submissions.repository import SubmissionRepository
from app.modules.submissions.schemas import GradeIn
from app.modules.users.models import User
from app.storage.base import StorageBackend


class SubmissionService:
    def __init__(
        self,
        repo: SubmissionRepository,
        assignment_repo: AssignmentRepository,
        course_repo: CourseRepository,
        storage: StorageBackend,
    ):
        self.repo = repo
        self.assignment_repo = assignment_repo
        self.course_repo = course_repo
        self.storage = storage

    def submit(
        self,
        assignment_id: int,
        file: UploadFile,
        student: User,
        enrollment_service: EnrollmentService,
    ) -> Submission:
        assignment = self.assignment_repo.get(assignment_id)
        if not assignment:
            raise NotFoundError("Assignment not found")

        enrollment_service.require_enrollment(student.id, assignment.course_id)

        url = self.storage.save(file, f"assignments/{assignment_id}/submissions")
        return self.repo.create(assignment_id=assignment_id, student_id=student.id, file_url=url)

    def list_for_assignment(self, assignment_id: int, instructor: User):
        assignment = self.assignment_repo.get(assignment_id)
        if not assignment:
            raise NotFoundError("Assignment not found")
        course = self.course_repo.get(assignment.course_id)
        if not course or course.instructor_id != instructor.id:
            raise NotFoundError("Assignment not found or not owned by you")
        return self.repo.list(assignment_id=assignment_id)

    def grade(self, submission_id: int, data: GradeIn, instructor: User) -> Submission:
        submission = self.repo.get(submission_id)
        if not submission:
            raise NotFoundError("Submission not found")

        assignment = self.assignment_repo.get(submission.assignment_id)
        course = self.course_repo.get(assignment.course_id) if assignment else None
        if not course or course.instructor_id != instructor.id:
            raise PermissionDeniedError("You do not own the course this submission belongs to")

        return self.repo.update(submission, grade=data.grade, feedback=data.feedback)
