from fastapi import APIRouter, HTTPException
from src.app.db_models import DiscordUser
from ..models import DiscordUserCreate, ActiveUpdate, NicknameUpdate
from typing import List, Optional, Union
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from src.app.db import SessionDep

router = APIRouter(prefix="/discord")


@router.get("")
async def get_discord(session: SessionDep, discord_id: Optional[str] = None):
    """
    Retrieves all discord users from the database, or single user matching discord_id parameter.
    """
    if discord_id:
        stmt = select(DiscordUser).where(DiscordUser.discord_id == discord_id)
        user = (await session.scalars(stmt)).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

    else:
        stmt = select(DiscordUser)
        user = (await session.scalars(stmt)).all()

    return user


@router.post("")
async def create_discord(
    session: SessionDep, discord_data: Union[DiscordUserCreate, List[DiscordUserCreate]]
):
    """
    Creates a new discord user in the database.
    """

    if isinstance(discord_data, DiscordUserCreate):
        discord_data = [discord_data]

    stmt = (
        insert(DiscordUser)
        .values([user.model_dump() for user in discord_data])
        .returning(DiscordUser)
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=["discord_id"],
        set_={
            "username": stmt.excluded.username,
            "nickname": stmt.excluded.nickname,
            "active": stmt.excluded.active,
        },
    )
    new_users = (await session.scalars(stmt)).all()
    await session.commit()
    return new_users


@router.post("/sync")
async def sync_discord(session: SessionDep, full_roster: List[DiscordUserCreate]):
    """
    Creates a new discord user in the database.
    """

    stmt = insert(DiscordUser).values([user.model_dump() for user in full_roster])
    stmt = stmt.on_conflict_do_update(
        index_elements=["discord_id"],
        set_={
            "username": stmt.excluded.username,
            "nickname": stmt.excluded.nickname,
            "active": stmt.excluded.active,
        },
    )
    await session.execute(stmt)
    await session.commit()

    stmt_deactivate = (
        update(DiscordUser)
        .where(~DiscordUser.discord_id.in_([user.discord_id for user in full_roster]))
        .values(active=False)
    )
    result = await session.execute(stmt_deactivate)
    await session.commit()

    return {
        "status": "synced",
        "processed_count": len(full_roster),
        "deactivated_count": result.rowcount,
    }


@router.patch("/active")
async def update_discord(session: SessionDep, discord_data: ActiveUpdate):
    """
    Updates an existing discord user's active status in the database.
    """
    stmt = (
        update(DiscordUser)
        .where(DiscordUser.discord_id == discord_data.discord_id)
        .values(active=discord_data.active)
        .returning(DiscordUser)
    )

    updated_user = (await session.scalars(stmt)).first()

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")

    await session.commit()
    await session.refresh(updated_user)

    return updated_user


@router.patch("/nickname")
async def update_discord(session: SessionDep, discord_data: NicknameUpdate):
    """
    Updates an existing discord user's nickname in the database.
    """
    stmt = (
        update(DiscordUser)
        .where(DiscordUser.discord_id == discord_data.discord_id)
        .values(nickname=discord_data.nickname)
        .returning(DiscordUser)
    )

    updated_user = (await session.scalars(stmt)).first()

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")

    await session.commit()
    await session.refresh(updated_user)

    return updated_user
