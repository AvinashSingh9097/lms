from typing import List

from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.router import get_assignment_repository
from app.modules.courses.repository import CourseRepository
from app.modules.courses.router import get_course_repository
from app.modules.enrollments.router import get_enrollment_service
from app.modules.enrollments.service import EnrollmentService
from app.modules.submissions.repository import SubmissionRepository
from app.modules.submissions.schemas import GradeIn, SubmissionOut
from app.modules.submissions.service import SubmissionService
from app.modules.users.models import RoleEnum, User
from app.storage.base import StorageBackend
from app.storage.factory import get_storage

router = APIRouter(prefix="/submissions", tags=["submissions"])


def get_submission_repository(db: Session = Depends(get_db)) -> SubmissionRepository:
    return SubmissionRepository(db)


def get_submission_service(
    repo: SubmissionRepository = Depends(get_submission_repository),
    assignment_repo: AssignmentRepository = Depends(get_assignment_repository),
    course_repo: CourseRepository = Depends(get_course_repository),
    storage: StorageBackend = Depends(get_storage),
) -> SubmissionService:
    return SubmissionService(repo, assignment_repo, course_repo, storage)


# ---- Student: submit ----
@router.post(
    "/assignments/{assignment_id}",
    response_model=SubmissionOut,
    dependencies=[Depends(require_role(RoleEnum.student))],
)
def submit_assignment(
    assignment_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(get_submission_service),
    enrollment_service: EnrollmentService = Depends(get_enrollment_service),
):
    return service.submit(assignment_id, file, current_user, enrollment_service)


# ---- Instructor: view submissions + grade ----
@router.get(
    "/assignments/{assignment_id}",
    response_model=List[SubmissionOut],
    dependencies=[Depends(require_role(RoleEnum.instructor))],
)
def list_submissions(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(get_submission_service),
):
    return service.list_for_assignment(assignment_id, current_user)


@router.post(
    "/{submission_id}/grade",
    response_model=SubmissionOut,
    dependencies=[Depends(require_role(RoleEnum.instructor))],
)
def grade_submission(
    submission_id: int,
    data: GradeIn,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(get_submission_service),
):
    return service.grade(submission_id, data, current_user)
