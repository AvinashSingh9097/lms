from app.common.base_repository import SQLAlchemyRepository
from app.modules.submissions.models import Submission


class SubmissionRepository(SQLAlchemyRepository[Submission]):
    model = Submission
