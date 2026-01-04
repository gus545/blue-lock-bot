from fastapi import APIRouter, HTTPException
from sqlalchemy.dialects.postgresql import insert
from src.app.db import SessionDep
from src.app.db_models import Team
from ..models import TeamCreate
from typing import List, Optional, Union
from sqlalchemy import select
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/teams")


@router.post("")
async def create_team(
    session: SessionDep, teams_data: Union[TeamCreate, List[TeamCreate]]
):
    """
    Creates a new team in the database.
    """
    if isinstance(teams_data, TeamCreate):
        teams_data = [teams_data]
    stmt = insert(Team).values([team.model_dump() for team in teams_data])
    stmt = stmt.on_conflict_do_update(
        index_elements=["name"],
        set_={
            "primary_color": stmt.excluded.primary_color,
            "secondary_color": stmt.excluded.secondary_color,
            "div": stmt.excluded.div,
            "shirt_style": stmt.excluded.shirt_style,
        },
    )
    stmt = stmt.returning(Team)

    result = await session.execute(stmt)
    await session.commit()

    return result.scalars().all() if len(teams_data) > 1 else result.scalars().first()


@router.get("")
async def get_teams(session: SessionDep, name: Optional[str] = None):
    """
    Retrieves all teams from the database.
    """
    if name:
        stmt = select(Team).where(Team.name == name)
        team = (await session.scalars(stmt)).first()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        return team
    else:
        stmt = select(Team)
        teams = (await session.scalars(stmt)).all()
        return teams


@router.get("/{id}")
async def get_team(session: SessionDep, id: int):
    """
    Retrieves a specific team by ID from the database.
    """
    stmt = select(Team).where(Team.id == id)
    team = (await session.scalars(stmt)).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


@router.get("/{id}/stats")
async def get_team_stats(session: SessionDep, id: int):
    """
    Retrieves the stats for a specific team by ID from the database.
    """
    stmt = (
        select(Team)
        .options(selectinload(Team.home_games), selectinload(Team.away_games))
        .where(Team.id == id)
    )
    team = (await session.scalars(stmt)).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    stats = team.stats
    return team.stats


@router.get("/standings/{div}")
async def get_standings(session: SessionDep, div: int):
    """
    Retrieves team standings for a division based on their stats.
    """
    from src.app.services.stats import get_standings

    teams = await get_standings(session, div)
    return teams
