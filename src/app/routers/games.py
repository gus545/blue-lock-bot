from fastapi import APIRouter, HTTPException
from ..models import GameCreate, ScrapedGame, AttendanceUpdate
from datetime import datetime
from pydantic import BaseModel
from typing import Optional, Union, List
from src.app.db import SessionDep
from sqlalchemy import literal, select, update
from sqlalchemy.orm import joinedload
from sqlalchemy.dialects.postgresql import insert
from src.app.db_models import DiscordUser, Game, Team, Attendance, RSVPStatus

router = APIRouter(prefix="/games")


@router.get("")
async def get_games(
    session: SessionDep,
    date: Optional[str] = None,
    limit: Optional[int] = 10,
    sort_by: Optional[str] = None,
    team_id: Optional[int] = None,
):
    """
    Retrieves all games from the database.
    """

    if limit < 0:
        raise HTTPException(status_code=400, detail="Limit cannot be negative")

    if limit > 100:
        limit = 100

    stmt = select(Game).options(joinedload(Game.home_team), joinedload(Game.away_team))

    if sort_by:
        if sort_by.startswith("-"):
            direction = "desc"
            field = sort_by[1:]
        else:
            direction = "asc"
            field = sort_by
        if field not in GameCreate.model_fields:
            raise HTTPException(status_code=400, detail="Invalid sort field")
        if direction == "asc":
            stmt = stmt.order_by(getattr(Game, field).asc())
        else:
            stmt = stmt.order_by(getattr(Game, field).desc())

    if date:
        if date[0] == "-":
            bound = "<"
            date = date[1:]
        else:
            bound = ">"
        date = datetime.fromisoformat(date.replace("Z", "+00:00"))
        if bound == "<":
            stmt = stmt.where(Game.date <= date)
        else:
            stmt = stmt.where(Game.date >= date)

    if team_id:
        stmt = stmt.where(
            (Game.home_team_id == team_id) | (Game.away_team_id == team_id)
        )

    stmt = stmt.limit(limit)

    games = (await session.scalars(stmt)).all()

    return games


@router.post("")
async def create_game(
    session: SessionDep, game_data: Union[ScrapedGame, List[ScrapedGame]]
):
    """
    Creates a new game in the database.
    """

    if isinstance(game_data, ScrapedGame):
        game_data = [game_data]

    unique_names = set()
    for game in game_data:
        unique_names.add(game.home_team)
        unique_names.add(game.away_team)

    stmt_team = select(Team).where(Team.name.in_(unique_names))

    db_teams = (await session.execute(stmt_team)).scalars().all()
    name_to_id = {team.name: team.id for team in db_teams}

    game_rows = []
    for game in game_data:
        home_id = name_to_id.get(game.home_team)
        away_id = name_to_id.get(game.away_team)

        if not home_id or not away_id:
            raise HTTPException(
                status_code=400,
                detail={"message": "Home team or away team missing.", "game": game},
            )

        game_rows.append(
            {
                "source_id": game.source_id,
                "home_team_id": home_id,
                "away_team_id": away_id,
                "date": game.date,
                "location": f"{game.field_name} - Field {game.field_num}",
                "home_score": game.home_score,
                "away_score": game.away_score,
                "info": game.info,
            }
        )

    stmt_game = insert(Game).values(game_rows)
    stmt_game = stmt_game.on_conflict_do_update(
        index_elements=["date", "location"],
        set_={
            "source_id": stmt_game.excluded.source_id,
            "home_team_id": stmt_game.excluded.home_team_id,
            "away_team_id": stmt_game.excluded.away_team_id,
            "home_score": stmt_game.excluded.home_score,
            "away_score": stmt_game.excluded.away_score,
            "info": stmt_game.excluded.info,
        },
    )

    await session.execute(stmt_game)
    await session.commit()

    return {"message": f"Added or updated {len(game_data)} games successfully."}


@router.get("/{source_id}")
async def get_game(source_id: str, session: SessionDep):
    """
    Retrieves a specific game by ID from the database.
    """
    stmt = select(Game).where(Game.source_id == source_id)
    game = (await session.scalars(stmt)).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@router.get("/{game_id}/attendance")
async def get_game_attendance(session: SessionDep, game_id: int):

    stmt = (
        select(Attendance)
        .where(Attendance.game_id == game_id)
        .options(joinedload(Attendance.user))
    )
    attendance = (await session.scalars(stmt)).all()
    in_dict = []
    out_dict = []
    maybe_dict = []
    pending_dict = []

    for user in attendance:
        if user.status == "IN":
            in_dict.append(user.user)
        elif user.status == "OUT":
            out_dict.append(user.user)
        elif user.status == "MAYBE":
            maybe_dict.append(user.user)
        else:
            pending_dict.append(user.user)

    return {
        "in": in_dict,
        "out": out_dict,
        "maybe": maybe_dict,
        "pending": pending_dict,
    }


@router.post("/{game_id}/attendance/init")
async def init_attendance(session: SessionDep, game_id: int):
    """
    Sets attendance for all active users to PENDING for a specific game, if not already set.
    """

    select_stmt = select(
        literal(game_id).label("game_id"),
        DiscordUser.id.label("user_id"),
        literal(RSVPStatus.PENDING).label("status"),
    ).where(DiscordUser.active == True)
    stmt = insert(Attendance).from_select(["game_id", "user_id", "status"], select_stmt)
    stmt = stmt.on_conflict_do_nothing(index_elements=["game_id", "user_id"])

    await session.execute(stmt)
    await session.commit()

    return await get_game_attendance(session, game_id)


@router.put("/{game_id}/attendance")
async def update_attendance(session: SessionDep, game_id: int, data: AttendanceUpdate):
    """
    Updates a user's attendance for a specific game.
    """

    user_subquery = (
        select(DiscordUser.id)
        .where(DiscordUser.discord_id == data.discord_id)
        .scalar_subquery()
    )

    stmt = (
        update(Attendance)
        .values(status=data.status)
        .where((Attendance.game_id == game_id) & (Attendance.user_id == user_subquery))
    )

    await session.execute(stmt)
    await session.commit()

    return await get_game_attendance(session, game_id)
