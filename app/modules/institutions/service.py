from app.common.exceptions import ConflictError
from app.modules.institutions.models import Institution
from app.modules.institutions.repository import InstitutionRepository
from app.modules.institutions.schemas import InstitutionCreate
from app.modules.users.models import User


class InstitutionService:
    def __init__(self, repo: InstitutionRepository):
        self.repo = repo

    def create(self, data: InstitutionCreate, current_user: User) -> Institution:
        # Router already restricts this action to admins via require_role;
        # the service still guards the invariant in case it's called from elsewhere.
        if self.repo.get_by_name(data.name):
            raise ConflictError(f"An institution named '{data.name}' already exists")

        return self.repo.create(
            name=data.name,
            description=data.description,
            created_by_id=current_user.id,
        )

    def list_all(self):
        return self.repo.list()
