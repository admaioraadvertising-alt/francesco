from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.models import ResearchProject, User
from app.db.session import get_db

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Missing bearer token.")
    token = authorization.split(" ", 1)[1]
    user_id = decode_access_token(token)
    user = await db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("User not found.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_owned_project(
    project_id: UUID,
    db: DbSession,
    user: CurrentUser,
) -> ResearchProject:
    result = await db.execute(select(ResearchProject).where(ResearchProject.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise NotFoundError("Research project not found.")
    if project.owner_id != user.id:
        raise ForbiddenError("You do not have access to this project.")
    return project
