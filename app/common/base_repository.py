"""
Repository pattern.

AbstractRepository defines the contract every module's repository follows.
SQLAlchemyRepository is a generic implementation modules subclass, only
setting `model` and adding any query methods specific to that entity.

This keeps services decoupled from SQLAlchemy specifics (in principle a
repository could be swapped for a different persistence backend without
touching the service layer).
"""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Type, List, Optional, Any

from sqlalchemy.orm import Session

ModelType = TypeVar("ModelType")


class AbstractRepository(ABC, Generic[ModelType]):
    @abstractmethod
    def get(self, id: int) -> Optional[ModelType]:
        ...

    @abstractmethod
    def list(self, **filters: Any) -> List[ModelType]:
        ...

    @abstractmethod
    def create(self, **data: Any) -> ModelType:
        ...

    @abstractmethod
    def update(self, db_obj: ModelType, **data: Any) -> ModelType:
        ...

    @abstractmethod
    def delete(self, db_obj: ModelType) -> None:
        ...


class SQLAlchemyRepository(AbstractRepository[ModelType]):
    """Generic CRUD repository. Subclass and set `model` to reuse this for any entity."""

    model: Type[ModelType]

    def __init__(self, db: Session):
        self.db = db

    def get(self, id: int) -> Optional[ModelType]:
        return self.db.query(self.model).filter(getattr(self.model, "id") == id).first()

    def list(self, **filters: Any) -> List[ModelType]:
        query = self.db.query(self.model)
        for field, value in filters.items():
            query = query.filter(getattr(self.model, field) == value)
        return query.all()

    def count(self) -> int:
        return self.db.query(self.model).count()

    def create(self, **data: Any) -> ModelType:
        obj = self.model(**data)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, db_obj: ModelType, **data: Any) -> ModelType:
        for field, value in data.items():
            setattr(db_obj, field, value)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def delete(self, db_obj: ModelType) -> None:
        self.db.delete(db_obj)
        self.db.commit()
