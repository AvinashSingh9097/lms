from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.modules.users.models import User
from app.core.database import get_db
from app.modules.users.models import RoleEnum
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserOut
from app.modules.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_user_service(repo: UserRepository = Depends(get_user_repository)) -> UserService:
    return UserService(repo)


@router.get(
    "",
    response_model=List[UserOut],
    dependencies=[Depends(require_role(RoleEnum.admin))],
)
def list_users(role: RoleEnum | None = None, repo: UserRepository = Depends(get_user_repository)):
    """Admin-only: list all users, optionally filtered by role."""
    return repo.list(**({"role": role} if role else {}))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
