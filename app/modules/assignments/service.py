from typing import Optional

from fastapi import UploadFile

from app.common.exceptions import NotFoundError
from app.modules.assignments.models import Assignment
from app.modules.assignments.repository import AssignmentRepository
from app.modules.courses.repository import CourseRepository
from app.modules.users.models import User
from app.storage.base import StorageBackend


class AssignmentService:
    def __init__(self, repo: AssignmentRepository, course_repo: CourseRepository, storage: StorageBackend):
        self.repo = repo
        self.course_repo = course_repo
        self.storage = storage

    def create(
        self,
        course_id: int,
        title: str,
        description: str,
        file: Optional[UploadFile],
        instructor: User,
    ) -> Assignment:
        course = self.course_repo.get(course_id)
        if not course or course.instructor_id != instructor.id:
            raise NotFoundError("Course not found or not owned by you")

        url = self.storage.save(file, f"courses/{course_id}/assignments") if file else None
        return self.repo.create(course_id=course_id, title=title, description=description, file_url=url)

    def get_owned_by_instructor(self, assignment_id: int, instructor: User) -> Assignment:
        assignment = self.repo.get(assignment_id)
        if not assignment:
            raise NotFoundError("Assignment not found")
        course = self.course_repo.get(assignment.course_id)
        if not course or course.instructor_id != instructor.id:
            raise NotFoundError("Assignment not found or not owned by you")
        return assignment
