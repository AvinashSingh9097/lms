from datetime import timedelta

from app.common.exceptions import ConflictError, NotFoundError, PermissionDeniedError, ValidationError
from app.core.config import settings
from app.core.security import generate_secure_token, hash_password
from app.core.time import utcnow
from app.modules.institutions.repository import InstitutionRepository
from app.modules.invitations.models import Invitation, InvitationStatus
from app.modules.invitations.repository import InvitationRepository
from app.modules.invitations.schemas import AcceptInvitationIn, InvitationCreate
from app.modules.users.models import RoleEnum, User
from app.modules.users.repository import UserRepository


class InvitationService:
    """
    Business rules for who may invite whom:
      - students          -> may not invite anyone
      - admins            -> may invite new admins (no institution) or instructors
                             (institution_id required and must exist)
      - instructors       -> may invite instructors or students, always into their
                             own institution (the institution_id they pass, if any,
                             is ignored and replaced with their own)
    """

    def __init__(self, repo: InvitationRepository, institution_repo: InstitutionRepository):
        self.repo = repo
        self.institution_repo = institution_repo

    def create_invitation(self, data: InvitationCreate, current_user: User) -> Invitation:
        institution_id = self._resolve_institution_id(data, current_user)

        return self.repo.create(
            email=data.email,
            role=data.role,
            institution_id=institution_id,
            invited_by_id=current_user.id,
            token=generate_secure_token(),
            status=InvitationStatus.pending,
            expires_at=utcnow() + timedelta(days=settings.INVITATION_EXPIRE_DAYS),
        )

    def _resolve_institution_id(self, data: InvitationCreate, current_user: User) -> int | None:
        if current_user.role == RoleEnum.student:
            raise PermissionDeniedError("Students cannot invite other users")

        if current_user.role == RoleEnum.admin:
            if data.role == RoleEnum.admin:
                return None
            if data.role == RoleEnum.instructor:
                if not data.institution_id:
                    raise ValidationError("institution_id is required when inviting an instructor")
                if not self.institution_repo.get(data.institution_id):
                    raise NotFoundError(f"Institution {data.institution_id} not found")
                return data.institution_id
            raise PermissionDeniedError(
                "Admins can invite admins or instructors. Ask an instructor to invite students."
            )

        # current_user.role == RoleEnum.instructor
        if data.role not in (RoleEnum.instructor, RoleEnum.student):
            raise PermissionDeniedError("Instructors can only invite instructors or students")
        if not current_user.institution_id:
            raise ValidationError("You must belong to an institution to invite others")
        return current_user.institution_id

    def accept_invitation(self, data: AcceptInvitationIn, user_repo: UserRepository) -> User:
        invitation = self.repo.get_by_token(data.token)
        if not invitation:
            raise NotFoundError("Invitation not found")
        if invitation.status != InvitationStatus.pending:
            raise ValidationError("This invitation has already been used or revoked")
        if invitation.expires_at < utcnow():
            raise ValidationError("This invitation has expired")
        if user_repo.get_by_username(data.username):
            raise ConflictError("Username already taken")

        user = user_repo.create(
            username=data.username,
            email=invitation.email,
            hashed_password=hash_password(data.password),
            role=invitation.role,
            institution_id=invitation.institution_id,
        )
        self.repo.update(invitation, status=InvitationStatus.accepted)
        return user
