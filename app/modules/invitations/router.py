from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.deps import require_role, get_current_user
from app.core.database import get_db
from app.modules.institutions.repository import InstitutionRepository
from app.modules.institutions.router import get_institution_repository
from app.modules.invitations.repository import InvitationRepository
from app.modules.invitations.schemas import InvitationCreate, InvitationOut
from app.modules.invitations.service import InvitationService
from app.modules.users.models import RoleEnum, User

router = APIRouter(prefix="/invitations", tags=["invitations"])


def get_invitation_repository(db: Session = Depends(get_db)) -> InvitationRepository:
    return InvitationRepository(db)


def get_invitation_service(
    repo: InvitationRepository = Depends(get_invitation_repository),
    institution_repo: InstitutionRepository = Depends(get_institution_repository),
) -> InvitationService:
    return InvitationService(repo, institution_repo)


@router.post(
    "",
    response_model=InvitationOut,
    dependencies=[Depends(require_role(RoleEnum.admin, RoleEnum.instructor))],
)
def create_invitation(
    data: InvitationCreate,
    current_user: User = Depends(get_current_user),
    service: InvitationService = Depends(get_invitation_service),
):
    """
    Admins invite: other admins, or instructors (must supply institution_id).
    Instructors invite: instructors or students, always into their own institution.
    The returned `token` is what would normally be emailed to the invitee - hand
    it to them so they can call POST /auth/accept-invite.
    """
    return service.create_invitation(data, current_user)
