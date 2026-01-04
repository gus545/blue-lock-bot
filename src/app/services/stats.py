from sqlalchemy import select, update
from src.app.db import SessionDep
from src.app.db_models import Team
from sqlalchemy.orm import joinedload
from fastapi import HTTPException
from sqlalchemy.orm import selectinload


async def get_standings(session: SessionDep, div: int):
    """
    Retrieves team standings for a division based on their stats.
    """

    stmt = (
        select(Team)
        .options(selectinload(Team.home_games), selectinload(Team.away_games))
        .where(Team.div == div)
    )

    teams = (await session.scalars(stmt)).all()
    if not teams:
        raise HTTPException(status_code=404, detail="No teams found for this division")
    team_objects = []
    for team in teams:

        team_objects.append({"name": team.name, "stats": team.stats})

    return team_objects
