from app.common.exceptions import ConflictError, ValidationError
from app.core.security import hash_password
from app.modules.users.models import User, RoleEnum
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import BootstrapAdminIn


class UserService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    def bootstrap_admin(self, data: BootstrapAdminIn) -> User:
        """Creates the very first user in the system, forced to the admin role.
        Only works once - after that, accounts are created via invitations only."""
        if self.repo.count() > 0:
            raise ValidationError(
                "The system already has an admin. New accounts must be created via an invitation."
            )
        if self.repo.get_by_username(data.username) or self.repo.get_by_email(data.email):
            raise ConflictError("Username or email already in use")

        return self.repo.create(
            username=data.username,
            email=data.email,
            hashed_password=hash_password(data.password),
            role=RoleEnum.admin,
            institution_id=None,
        )
