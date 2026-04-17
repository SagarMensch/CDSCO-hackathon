import uuid
from functools import cache

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db_session
from app.models.models import User

security_scheme = HTTPBearer()


@cache
def _role_permissions() -> dict[str, set[str]]:
    return {
        "CDSCO_OFFICER": {
            "documents:read",
            "documents:review",
            "sae:read",
            "sae:review",
            "query:ask",
            "completeness:check",
            "dashboard:read",
            "diff:read",
        },
        "SPONSOR": {
            "documents:submit",
            "documents:read_own",
            "sae:submit",
            "query:ask",
            "dashboard:read_own",
        },
        "INVESTIGATOR": {
            "sae:submit",
            "sae:read_own",
            "query:ask",
        },
        "ADMIN": {
            "users:manage",
            "system:manage",
            "audit:read",
        },
    }


class AuthContext:
    def __init__(self, user_id: uuid.UUID, role: str, sponsor_id: uuid.UUID | None):
        self.user_id = user_id
        self.role = role
        self.sponsor_id = sponsor_id
        self.permissions = _role_permissions().get(role, set())

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def require_permission(self, permission: str) -> None:
        if not self.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission}",
            )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db_session),
) -> AuthContext:
    token_data = decode_token(credentials.credentials)
    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    if token_data.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id_str = token_data.get("sub")
    if user_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    try:
        user_id = uuid.UUID(str(user_id_str))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identifier",
        )

    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    return AuthContext(
        user_id=user.id,
        role=user.role,
        sponsor_id=user.sponsor_id,
    )


def require_role(*roles: str):
    async def _check(auth: AuthContext = Depends(get_current_user)) -> AuthContext:
        if auth.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{auth.role}' not authorized. Required: {', '.join(roles)}",
            )
        return auth

    return _check


def require_permission(permission: str):
    async def _check(auth: AuthContext = Depends(get_current_user)) -> AuthContext:
        auth.require_permission(permission)
        return auth

    return _check
