from typing import Optional

from app.common.base_repository import SQLAlchemyRepository
from app.modules.institutions.models import Institution


class InstitutionRepository(SQLAlchemyRepository[Institution]):
    model = Institution

    def get_by_name(self, name: str) -> Optional[Institution]:
        return self.db.query(Institution).filter(Institution.name == name).first()
