import enum
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.time import utcnow
from app.modules.users.models import RoleEnum

if TYPE_CHECKING:
    from app.modules.users.models import User
    from app.modules.institutions.models import Institution


class InvitationStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    revoked = "revoked"


class Invitation(Base):
    __tablename__ = "invitations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(120))
    role: Mapped[RoleEnum]

    # Required for instructor/student invitations, null for admin invitations.
    institution_id: Mapped[Optional[int]] = mapped_column(ForeignKey("institutions.id"))

    invited_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    token: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    status: Mapped[InvitationStatus] = mapped_column(default=InvitationStatus.pending)

    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    expires_at: Mapped[datetime]

    invited_by: Mapped["User"] = relationship(back_populates="invitations_sent")
    institution: Mapped[Optional["Institution"]] = relationship()
