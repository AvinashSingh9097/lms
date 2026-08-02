from typing import Optional

from pydantic import BaseModel, EmailStr, ConfigDict

from app.modules.users.models import RoleEnum


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    role: RoleEnum
    institution_id: Optional[int]
    is_active: bool


class BootstrapAdminIn(BaseModel):
    """Used only for the very first user in the system."""
    username: str
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
