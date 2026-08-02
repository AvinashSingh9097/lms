from typing import Optional

from app.common.base_repository import SQLAlchemyRepository
from app.modules.invitations.models import Invitation


class InvitationRepository(SQLAlchemyRepository[Invitation]):
    model = Invitation

    def get_by_token(self, token: str) -> Optional[Invitation]:
        return self.db.query(Invitation).filter(Invitation.token == token).first()
