import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, field_validator

from ..db.models import User
from ..db.session import DB
from ..security.access import is_client, project_or_404
from ..security.auth import current_user, require

Me = Annotated[User, Depends(current_user)]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def _storable(cls, v):
        if isinstance(v, str) and "\x00" in v:  # o banco não guarda este caractere
            raise ValueError("O texto tem um caractere inválido.")
        return v


def staff(user: Me) -> User:
    if is_client(user):
        raise HTTPException(403, "Seu perfil não permite esta ação.")
    return user


Staff = Annotated[User, Depends(staff)]


def Can(permission: str):
    return Annotated[User, Depends(require(permission))]


def project(project_id: uuid.UUID, user: Me, db: DB):
    return project_or_404(db, user, project_id)


def row(x, *fields, **extra) -> dict:
    def conv(v):
        return str(v) if isinstance(v, uuid.UUID) else v.isoformat() if isinstance(v, (datetime, date)) else float(v) if isinstance(v, Decimal) else v
    return {f: conv(getattr(x, f)) for f in fields} | extra
