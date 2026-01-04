from datetime import datetime
import enum
from functools import cached_property
from time import time
from typing import List
from typing import Optional
from sqlalchemy import DateTime, Enum, ForeignKey, UniqueConstraint
from sqlalchemy import String
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    reconstructor,
)
from sqlalchemy import Table, Column, func, event
from sqlalchemy.ext.hybrid import hybrid_property

GAMES_TABLE_VERSION = time()


def mark_games_dirty(*args):
    global GAMES_TABLE_VERSION
    GAMES_TABLE_VERSION = time()


class Base(DeclarativeBase):
    pass


class Team(Base):
    __tablename__ = "teams"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._stats = None
        self._stats_version = None

    @reconstructor
    def init_on_load(self):
        self._stats = None
        self._stats_version = None

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    primary_color: Mapped[str] = mapped_column(String(30))
    secondary_color: Mapped[str] = mapped_column(String(30))
    shirt_style: Mapped[str] = mapped_column(String(30))
    div: Mapped[int] = mapped_column()

    home_games: Mapped[List["Game"]] = relationship(
        "Game",
        back_populates="home_team",
        foreign_keys="[Game.home_team_id]",
    )
    away_games: Mapped[List["Game"]] = relationship(
        "Game",
        back_populates="away_team",
        foreign_keys="[Game.away_team_id]",
    )

    @property
    def stats(self):
        if self._stats is None or self._stats_version != GAMES_TABLE_VERSION:
            self._stats = self._recalculate_stats()
            self._stats_version = GAMES_TABLE_VERSION
        return self._stats

    def _recalculate_stats(self):
        data = {
            "wins": 0,
            "losses": 0,
            "ties": 0,
            "points": 0,
            "goals_for": 0,
            "goals_against": 0,
            "goal_difference": 0,
            "games_played": 0,
        }
        for game in self.all_games():
            if game.home_score is None or game.away_score is None:
                continue
            data["games_played"] += 1
            if game.home_team_id == self.id:
                data["goals_for"] += game.home_score
                data["goals_against"] += game.away_score
                if game.home_score > game.away_score:
                    data["wins"] += 1
                    data["points"] += 3
                elif game.home_score < game.away_score:
                    data["losses"] += 1
                else:
                    data["ties"] += 1
                    data["points"] += 1
            elif game.away_team_id == self.id:
                data["goals_for"] += game.away_score
                data["goals_against"] += game.home_score
                if game.away_score > game.home_score:
                    data["wins"] += 1
                    data["points"] += 3
                elif game.away_score < game.home_score:
                    data["losses"] += 1
                else:
                    data["ties"] += 1
                    data["points"] += 1
        data["goal_difference"] = data["goals_for"] - data["goals_against"]
        return data

    def __repr__(self) -> str:
        return f"Team(id={self.id!r}, name={self.name!r})"

    def all_games(self):
        return self.home_games + self.away_games


class RSVPStatus(str, enum.Enum):
    IN = "IN"
    OUT = "OUT"
    MAYBE = "MAYBE"
    PENDING = "PENDING"


class Attendance(Base):
    __tablename__ = "attendances"

    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("discord_users.id"), primary_key=True
    )

    status: Mapped[RSVPStatus] = mapped_column(
        Enum(RSVPStatus), default=RSVPStatus.PENDING
    )

    game: Mapped["Game"] = relationship(back_populates="attendances")
    user: Mapped["DiscordUser"] = relationship(back_populates="attendances")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), onupdate=func.now(), server_default=func.now()
    )


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[str] = mapped_column(unique=True)
    location: Mapped[str] = mapped_column()
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    home_score: Mapped[int | None] = mapped_column(default=None)
    away_score: Mapped[int | None] = mapped_column(default=None)
    info: Mapped[str | None] = mapped_column(default=None)

    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))

    home_team: Mapped["Team"] = relationship(
        "Team", foreign_keys=[home_team_id], back_populates="home_games"
    )
    away_team: Mapped["Team"] = relationship(
        "Team", foreign_keys=[away_team_id], back_populates="away_games"
    )

    attendances: Mapped[List["Attendance"]] = relationship(back_populates="game")

    def __repr__(self) -> str:
        return f"Game(id={self.id!r}, date={self.date!r}, home_team_id={self.home_team_id!r}, away_team_id={self.away_team_id!r})"

    __table_args__ = (
        UniqueConstraint("date", "location", name="unique_game_time_place"),
    )


@event.listens_for(Game, "after_insert")
@event.listens_for(Game, "after_update")
@event.listens_for(Game, "after_delete")
def on_game_change(mapper, connection, target):
    mark_games_dirty()


class DiscordUser(Base):
    __tablename__ = "discord_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    discord_id: Mapped[str] = mapped_column(unique=True)
    username: Mapped[str] = mapped_column()
    nickname: Mapped[str | None] = mapped_column(default=None)
    active: Mapped[bool] = mapped_column(default=True)

    attendances: Mapped[List["Attendance"]] = relationship(back_populates="user")
