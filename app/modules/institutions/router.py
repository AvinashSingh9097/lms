from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.institutions.repository import InstitutionRepository
from app.modules.institutions.schemas import InstitutionCreate, InstitutionOut
from app.modules.institutions.service import InstitutionService
from app.modules.users.models import RoleEnum, User

router = APIRouter(prefix="/institutions", tags=["institutions"])


def get_institution_repository(db: Session = Depends(get_db)) -> InstitutionRepository:
    return InstitutionRepository(db)


def get_institution_service(
    repo: InstitutionRepository = Depends(get_institution_repository),
) -> InstitutionService:
    return InstitutionService(repo)


@router.post("", response_model=InstitutionOut, dependencies=[Depends(require_role(RoleEnum.admin))])
def create_institution(
    data: InstitutionCreate,
    current_user: User = Depends(get_current_user),
    service: InstitutionService = Depends(get_institution_service),
):
    return service.create(data, current_user)


@router.get("", response_model=List[InstitutionOut])
def list_institutions(service: InstitutionService = Depends(get_institution_service)):
    return service.list_all()
