from app.common.base_repository import SQLAlchemyRepository
from app.modules.content.models import Video, Note


class VideoRepository(SQLAlchemyRepository[Video]):
    model = Video


class NoteRepository(SQLAlchemyRepository[Note]):
    model = Note
