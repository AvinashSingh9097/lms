from typing import List

from fastapi import APIRouter, Depends, Form, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.content.repository import NoteRepository, VideoRepository
from app.modules.content.schemas import NoteOut, VideoOut
from app.modules.content.service import ContentService
from app.modules.courses.repository import CourseRepository
from app.modules.courses.router import get_course_repository
from app.modules.enrollments.router import get_enrollment_service
from app.modules.enrollments.service import EnrollmentService
from app.modules.users.models import RoleEnum, User
from app.storage.base import StorageBackend
from app.storage.factory import get_storage

router = APIRouter(prefix="/content", tags=["content"])


def get_video_repository(db: Session = Depends(get_db)) -> VideoRepository:
    return VideoRepository(db)


def get_note_repository(db: Session = Depends(get_db)) -> NoteRepository:
    return NoteRepository(db)


def get_content_service(
    video_repo: VideoRepository = Depends(get_video_repository),
    note_repo: NoteRepository = Depends(get_note_repository),
    course_repo: CourseRepository = Depends(get_course_repository),
    storage: StorageBackend = Depends(get_storage),
) -> ContentService:
    return ContentService(video_repo, note_repo, course_repo, storage)


# ---- Instructor: upload ----
@router.post(
    "/courses/{course_id}/videos",
    response_model=VideoOut,
    dependencies=[Depends(require_role(RoleEnum.instructor))],
)
def upload_video(
    course_id: int,
    title: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: ContentService = Depends(get_content_service),
):
    return service.upload_video(course_id, title, file, current_user)


@router.post(
    "/courses/{course_id}/notes",
    response_model=NoteOut,
    dependencies=[Depends(require_role(RoleEnum.instructor))],
)
def upload_note(
    course_id: int,
    title: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: ContentService = Depends(get_content_service),
):
    return service.upload_note(course_id, title, file, current_user)


# ---- Student: list / download notes ----
@router.get(
    "/courses/{course_id}/notes",
    response_model=List[NoteOut],
    dependencies=[Depends(require_role(RoleEnum.student))],
)
def list_notes(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: ContentService = Depends(get_content_service),
    enrollment_service: EnrollmentService = Depends(get_enrollment_service),
):
    return service.list_notes_for_student(course_id, current_user, enrollment_service)


@router.get("/notes/{note_id}/download", dependencies=[Depends(require_role(RoleEnum.student))])
def download_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    service: ContentService = Depends(get_content_service),
    enrollment_service: EnrollmentService = Depends(get_enrollment_service),
):
    note = service.get_note_for_download(note_id, current_user, enrollment_service)
    if note.file_url.startswith("http"):
        return {"download_url": note.file_url}
    return FileResponse(note.file_url, filename=note.title)
