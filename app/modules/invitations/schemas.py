from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, ConfigDict

from app.modules.invitations.models import InvitationStatus
from app.modules.users.models import RoleEnum


class InvitationCreate(BaseModel):
    email: EmailStr
    role: RoleEnum
    # Required when an admin invites an instructor. Ignored (auto-filled) when
    # an instructor sends the invite - it's always their own institution.
    institution_id: Optional[int] = None


class InvitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: RoleEnum
    institution_id: Optional[int]
    status: InvitationStatus
    token: str
    expires_at: datetime


class AcceptInvitationIn(BaseModel):
    token: str
    username: str
    password: str
