from datetime import datetime
from typing import List, TYPE_CHECKING

from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.time import utcnow

if TYPE_CHECKING:
    from app.modules.institutions.models import Institution
    from app.modules.users.models import User
    from app.modules.enrollments.models import Enrollment
    from app.modules.content.models import Video, Note
    from app.modules.assignments.models import Assignment


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")

    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"))
    instructor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    institution: Mapped["Institution"] = relationship(back_populates="courses")
    instructor: Mapped["User"] = relationship(back_populates="courses_taught")
    enrollments: Mapped[List["Enrollment"]] = relationship(back_populates="course")
    videos: Mapped[List["Video"]] = relationship(back_populates="course")
    notes: Mapped[List["Note"]] = relationship(back_populates="course")
    assignments: Mapped[List["Assignment"]] = relationship(back_populates="course")
