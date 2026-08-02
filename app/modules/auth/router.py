from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.common.deps import get_current_user
from app.core.database import get_db
from app.modules.auth.repository import RefreshTokenRepository
from app.modules.auth.schemas import LogoutIn, RefreshIn
from app.modules.auth.service import AuthService
from app.modules.invitations.router import get_invitation_service
from app.modules.invitations.schemas import AcceptInvitationIn
from app.modules.invitations.service import InvitationService
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.router import get_user_repository, get_user_service
from app.modules.users.schemas import BootstrapAdminIn, Token, UserOut
from app.modules.users.service import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


def get_refresh_token_repository(db: Session = Depends(get_db)) -> RefreshTokenRepository:
    return RefreshTokenRepository(db)


def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repository),
    refresh_repo: RefreshTokenRepository = Depends(get_refresh_token_repository),
) -> AuthService:
    return AuthService(user_repo, refresh_repo)


@router.post("/bootstrap-admin", response_model=UserOut)
def bootstrap_admin(data: BootstrapAdminIn, service: UserService = Depends(get_user_service)):
    """Creates the very first user in a brand-new system, forced to the admin role.
    Fails once any user already exists - after that, use invitations instead."""
    return service.bootstrap_admin(data)


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: AuthService = Depends(get_auth_service),
):
    """Returns a short-lived access_token plus a longer-lived refresh_token."""
    return service.login(form_data.username, form_data.password)


@router.post("/refresh", response_model=Token)
def refresh(data: RefreshIn, service: AuthService = Depends(get_auth_service)):
    """Exchanges a valid refresh_token for a brand new access/refresh pair.
    The old refresh_token is revoked (single-use / rotation)."""
    return service.refresh(data.refresh_token)


@router.post("/logout")
def logout(data: LogoutIn, service: AuthService = Depends(get_auth_service)):
    """Revokes one specific refresh token (logs out this device only)."""
    service.logout(data.refresh_token)
    return {"detail": "Logged out"}


@router.post("/logout-all")
def logout_all(
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
):
    """Revokes every refresh token and invalidates every outstanding access
    token for the current user. Use this if a token may have been compromised."""
    service.logout_all(current_user)
    return {"detail": "Logged out from all devices"}


@router.post("/accept-invite", response_model=UserOut)
def accept_invite(
    data: AcceptInvitationIn,
    invitation_service: InvitationService = Depends(get_invitation_service),
    user_repo: UserRepository = Depends(get_user_repository),
):
    """Redeems an invitation token (obtained from POST /invitations) to create an account."""
    return invitation_service.accept_invitation(data, user_repo)
