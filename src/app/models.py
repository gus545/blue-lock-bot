from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from pydantic import Field, ConfigDict
from enum import Enum


class ScrapedGame(BaseModel):
    source_id: str
    home_team: str
    away_team: str
    home_score: Optional[int]
    away_score: Optional[int]
    field_name: str
    field_num: int
    date: datetime
    info: Optional[str] = None


class GameCreate(BaseModel):
    source_id: str
    home_team_id: int
    away_team_id: int
    date: str
    location: str
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    info: Optional[str] = None


class TeamCreate(BaseModel):
    name: str
    primary_color: str
    secondary_color: str
    shirt_style: str
    div: int


class DiscordUserCreate(BaseModel):
    discord_id: str
    username: str
    nickname: Optional[str] = None
    active: bool = True


class ActiveUpdate(BaseModel):
    discord_id: str
    active: bool


class AttendanceUpdate(BaseModel):
    discord_id: str
    status: str = Field(..., pattern="^(IN|OUT|MAYBE)$")


class NicknameUpdate(BaseModel):
    discord_id: str
    nickname: Optional[str] = None
