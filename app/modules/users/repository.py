from typing import Optional

from app.common.base_repository import SQLAlchemyRepository
from app.modules.users.models import User


class UserRepository(SQLAlchemyRepository[User]):
    model = User

    def get_by_username(self, username: str) -> Optional[User]:
        return self.db.query(User).filter(User.username == username).first()

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()
