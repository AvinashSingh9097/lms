from datetime import datetime
from typing import List, TYPE_CHECKING

from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.time import utcnow

if TYPE_CHECKING:
    from app.modules.users.models import User
    from app.modules.courses.models import Course


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    # use_alter=True breaks the users<->institutions FK cycle (users.institution_id
    # points here, this points back to users.id) so SQLAlchemy can correctly order
    # CREATE/DROP TABLE statements instead of warning it can't resolve the cycle.
    created_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", use_alter=True, name="fk_institutions_created_by_id_users")
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    members: Mapped[List["User"]] = relationship(
        back_populates="institution", foreign_keys="User.institution_id"
    )
    courses: Mapped[List["Course"]] = relationship(back_populates="institution")
