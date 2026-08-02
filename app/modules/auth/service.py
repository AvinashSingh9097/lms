from datetime import timedelta

from app.common.exceptions import AuthenticationError
from app.core.config import settings
from app.core.security import create_access_token, generate_secure_token, verify_password
from app.core.time import utcnow
from app.modules.auth.repository import RefreshTokenRepository
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import Token


class AuthService:
    def __init__(self, user_repo: UserRepository, refresh_repo: RefreshTokenRepository):
        self.user_repo = user_repo
        self.refresh_repo = refresh_repo

    def _issue_tokens(self, user: User) -> Token:
        access_token = create_access_token(
            {"sub": user.username, "role": user.role.value, "token_version": user.token_version}
        )
        refresh_value = generate_secure_token()
        self.refresh_repo.create(
            user_id=user.id,
            token=refresh_value,
            revoked=False,
            expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        return Token(access_token=access_token, refresh_token=refresh_value)

    def login(self, username: str, password: str) -> Token:
        user = self.user_repo.get_by_username(username)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Incorrect username or password")
        return self._issue_tokens(user)

    def refresh(self, refresh_token_value: str) -> Token:
        record = self.refresh_repo.get_by_token(refresh_token_value)
        if not record or record.revoked or record.expires_at < utcnow():
            raise AuthenticationError("Refresh token is invalid, revoked, or expired")

        user = self.user_repo.get(record.user_id)
        if not user or not user.is_active:
            raise AuthenticationError("User not found or inactive")

        # Rotate: the old refresh token is single-use. If it's ever presented
        # again (e.g. it was stolen and both the attacker and the real user try
        # to use it), this line means only the first one to redeem it wins.
        self.refresh_repo.update(record, revoked=True)
        return self._issue_tokens(user)

    def logout(self, refresh_token_value: str) -> None:
        """Revokes one specific session (this device only)."""
        record = self.refresh_repo.get_by_token(refresh_token_value)
        if record and not record.revoked:
            self.refresh_repo.update(record, revoked=True)

    def logout_all(self, user: User) -> None:
        """Revokes every refresh token AND invalidates every already-issued
        access token for this user, by bumping token_version. Use this for
        'I think my account/token was compromised, log me out everywhere.'"""
        self.refresh_repo.revoke_all_for_user(user.id)
        self.user_repo.update(user, token_version=user.token_version + 1)
