from fastapi import APIRouter, Depends, Form, UploadFile, File
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.schemas import AssignmentOut
from app.modules.assignments.service import AssignmentService
from app.modules.courses.repository import CourseRepository
from app.modules.courses.router import get_course_repository
from app.modules.users.models import RoleEnum, User
from app.storage.base import StorageBackend
from app.storage.factory import get_storage

router = APIRouter(prefix="/assignments", tags=["assignments"])


def get_assignment_repository(db: Session = Depends(get_db)) -> AssignmentRepository:
    return AssignmentRepository(db)


def get_assignment_service(
    repo: AssignmentRepository = Depends(get_assignment_repository),
    course_repo: CourseRepository = Depends(get_course_repository),
    storage: StorageBackend = Depends(get_storage),
) -> AssignmentService:
    return AssignmentService(repo, course_repo, storage)


@router.post(
    "/courses/{course_id}",
    response_model=AssignmentOut,
    dependencies=[Depends(require_role(RoleEnum.instructor))],
)
def create_assignment(
    course_id: int,
    title: str = Form(...),
    description: str = Form(""),
    file: UploadFile = File(None),
    current_user: User = Depends(get_current_user),
    service: AssignmentService = Depends(get_assignment_service),
):
    return service.create(course_id, title, description, file, current_user)
