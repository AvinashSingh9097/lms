from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.modules.users.models import User, RoleEnum
from app.modules.users.repository import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    username = payload.get("sub")
    token_version = payload.get("token_version")
    if username is None:
        raise credentials_exception

    user = UserRepository(db).get_by_username(username)
    if user is None or not user.is_active:
        raise credentials_exception

    # If logout-all (or a future password-change flow) bumped token_version,
    # every access token issued before that point stops working immediately,
    # even though its signature and expiry are still technically valid.
    if token_version is None or token_version != user.token_version:
        raise credentials_exception

    return user


def require_role(*roles: RoleEnum):
    """Dependency factory: require_role(RoleEnum.admin, RoleEnum.instructor)"""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {[r.value for r in roles]}",
            )
        return user

    return checker
