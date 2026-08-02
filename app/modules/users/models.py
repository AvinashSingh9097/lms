import enum
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.time import utcnow

if TYPE_CHECKING:
    from app.modules.institutions.models import Institution
    from app.modules.courses.models import Course
    from app.modules.enrollments.models import Enrollment
    from app.modules.submissions.models import Submission
    from app.modules.invitations.models import Invitation


class RoleEnum(str, enum.Enum):
    admin = "admin"
    instructor = "instructor"
    student = "student"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[RoleEnum] = mapped_column(default=RoleEnum.student)

    # Bumped on logout-all / password change to invalidate every previously
    # issued access token at once (they carry the version they were issued with).
    token_version: Mapped[int] = mapped_column(default=0)

    # Admins aren't tied to an institution. Instructors/students are.
    institution_id: Mapped[Optional[int]] = mapped_column(ForeignKey("institutions.id"))

    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    institution: Mapped[Optional["Institution"]] = relationship(
        back_populates="members", foreign_keys=[institution_id]
    )
    courses_taught: Mapped[List["Course"]] = relationship(back_populates="instructor")
    enrollments: Mapped[List["Enrollment"]] = relationship(back_populates="student")
    submissions: Mapped[List["Submission"]] = relationship(back_populates="student")
    invitations_sent: Mapped[List["Invitation"]] = relationship(back_populates="invited_by")
