from app.common.base_repository import SQLAlchemyRepository
from app.modules.assignments.models import Assignment


class AssignmentRepository(SQLAlchemyRepository[Assignment]):
    model = Assignment
