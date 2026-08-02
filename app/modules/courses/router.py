from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.courses.repository import CourseRepository
from app.modules.courses.schemas import CourseCreate, CourseOut
from app.modules.courses.service import CourseService
from app.modules.users.models import RoleEnum, User

router = APIRouter(prefix="/courses", tags=["courses"])


def get_course_repository(db: Session = Depends(get_db)) -> CourseRepository:
    return CourseRepository(db)


def get_course_service(repo: CourseRepository = Depends(get_course_repository)) -> CourseService:
    return CourseService(repo)


@router.post("", response_model=CourseOut, dependencies=[Depends(require_role(RoleEnum.instructor))])
def create_course(
    data: CourseCreate,
    current_user: User = Depends(get_current_user),
    service: CourseService = Depends(get_course_service),
):
    return service.create(data, current_user)


@router.get("", response_model=List[CourseOut])
def list_courses(service: CourseService = Depends(get_course_service)):
    return service.list_all()
