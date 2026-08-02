from fastapi import UploadFile

from app.common.exceptions import NotFoundError, PermissionDeniedError
from app.modules.content.models import Note, Video
from app.modules.content.repository import NoteRepository, VideoRepository
from app.modules.courses.repository import CourseRepository
from app.modules.enrollments.service import EnrollmentService
from app.modules.users.models import User
from app.storage.base import StorageBackend


class ContentService:
    def __init__(
        self,
        video_repo: VideoRepository,
        note_repo: NoteRepository,
        course_repo: CourseRepository,
        storage: StorageBackend,
    ):
        self.video_repo = video_repo
        self.note_repo = note_repo
        self.course_repo = course_repo
        self.storage = storage

    def _own_course_or_raise(self, course_id: int, instructor: User):
        course = self.course_repo.get(course_id)
        if not course or course.instructor_id != instructor.id:
            raise NotFoundError("Course not found or not owned by you")
        return course

    def upload_video(self, course_id: int, title: str, file: UploadFile, instructor: User) -> Video:
        self._own_course_or_raise(course_id, instructor)
        url = self.storage.save(file, f"courses/{course_id}/videos")
        return self.video_repo.create(course_id=course_id, title=title, file_url=url)

    def upload_note(self, course_id: int, title: str, file: UploadFile, instructor: User) -> Note:
        self._own_course_or_raise(course_id, instructor)
        url = self.storage.save(file, f"courses/{course_id}/notes")
        return self.note_repo.create(course_id=course_id, title=title, file_url=url)

    def list_notes_for_student(self, course_id: int, student: User, enrollment_service: EnrollmentService):
        enrollment_service.require_enrollment(student.id, course_id)
        return self.note_repo.list(course_id=course_id)

    def get_note_for_download(self, note_id: int, student: User, enrollment_service: EnrollmentService) -> Note:
        note = self.note_repo.get(note_id)
        if not note:
            raise NotFoundError("Note not found")
        enrollment_service.require_enrollment(student.id, note.course_id)
        return note
