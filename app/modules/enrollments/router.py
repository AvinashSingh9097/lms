from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.courses.router import get_course_repository
from app.modules.courses.repository import CourseRepository
from app.modules.enrollments.repository import EnrollmentRepository
from app.modules.enrollments.schemas import EnrollmentOut
from app.modules.enrollments.service import EnrollmentService
from app.modules.users.models import RoleEnum, User

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


def get_enrollment_repository(db: Session = Depends(get_db)) -> EnrollmentRepository:
    return EnrollmentRepository(db)


def get_enrollment_service(
    repo: EnrollmentRepository = Depends(get_enrollment_repository),
    course_repo: CourseRepository = Depends(get_course_repository),
) -> EnrollmentService:
    return EnrollmentService(repo, course_repo)


@router.post(
    "/{course_id}",
    response_model=EnrollmentOut,
    dependencies=[Depends(require_role(RoleEnum.student))],
)
def enroll(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: EnrollmentService = Depends(get_enrollment_service),
):
    return service.enroll(course_id, current_user)


@router.get(
    "/me",
    response_model=List[EnrollmentOut],
    dependencies=[Depends(require_role(RoleEnum.student))],
)
def my_enrollments(
    current_user: User = Depends(get_current_user),
    service: EnrollmentService = Depends(get_enrollment_service),
):
    return service.list_for_student(current_user.id)
