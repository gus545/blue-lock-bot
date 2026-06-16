# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

A Discord bot for managing soccer league schedules, standings, and player attendance for Ottawa Footy Sevens. It consists of two processes that run side-by-side:

- **FastAPI REST API** (`src/app/`) — stores/serves game, team, and attendance data from PostgreSQL
- **Discord Bot** (`src/bot/`) — presents slash commands and interactive buttons to Discord users by calling the API

The bot never talks directly to the database; all persistence goes through the API.

## Running the Project

**With Docker (recommended):**
```bash
# Development
docker-compose -f docker-compose.dev.yml up

# Production
docker-compose up -d
```

**Manually (requires a running PostgreSQL):**
```bash
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start API (from repo root)
uvicorn src.app.main:app --host 0.0.0.0 --port 8000

# Start bot (from src/bot/ directory, not repo root)
cd src/bot && python main.py
```

**Generate a new Alembic migration after changing db_models.py:**
```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

There are no automated tests in this codebase.

## Required Environment Variables

```env
DB_URL=postgresql+asyncpg://user:password@db:5432/leaguedb
BOT_TOKEN=your_discord_bot_token
TEAM_NAME=Your Team Name          # must match a team name in the DB
SERVER_ID=your_discord_server_id
TEAM_DIV=6                        # default division for standings
ANNOUNCEMENT_CHANNEL_ID=channel_id
TERTIARY_COLOR=color_name         # fallback uniform color for clashes
BASE_API_URL=http://api:8000
```

## Architecture Details

### FastAPI API (`src/app/`)

- **`db.py`** — creates the async SQLAlchemy engine and exposes `SessionDep` (a FastAPI `Annotated` dependency) used in all routers.
- **`db_models.py`** — SQLAlchemy ORM models. `Team.stats` is a cached property invalidated by `GAMES_TABLE_VERSION`, a module-level timestamp bumped by SQLAlchemy `after_insert/update/delete` events on `Game`. This means stats are computed in Python from eagerly-loaded relationships, not SQL aggregates.
- **`models.py`** — Pydantic request schemas. `ScrapedGame` accepts team names (strings); the games router resolves them to DB IDs internally.
- **Upsert pattern**: All create endpoints use PostgreSQL `INSERT ... ON CONFLICT DO UPDATE`. Games upsert on `(date, location)`; teams on `name`; discord users on `discord_id`.
- **`GET /games` filtering**: `date` query param supports a `-` prefix to mean "before this date" (for latest games) vs. no prefix for "after" (for upcoming). `sort_by` supports a `-` prefix for descending.

### Discord Bot (`src/bot/`)

- **`main.py`** — defines `LeagueBot` (subclass of `commands.Bot`). On startup it creates an `aiohttp.ClientSession`, instantiates `LeagueClient`, loads three cogs, and registers the persistent `AttendanceView`. On `on_ready` it auto-syncs the Discord server roster to the API.
- **`services/api.py`** — `LeagueClient` wraps all HTTP calls to the API. It is the only place that makes outbound requests.
- **Cogs** (`cogs/`): `games.py` handles `/latest` and `/upcoming`; `teams.py` handles `/stats` and `/standings`; `attendance.py` handles `/attendance` (owner-only).
- **`views/attendance.py`** — `AttendanceView` uses `timeout=None` so Discord buttons persist across bot restarts. The `game_id` is stored in the embed footer to route button clicks to the correct API call.
- **Slash command sync**: After deploying, run `!sync` in Discord (bot owner only) to register slash commands with the server.
- **Roster sync**: On bot startup, members with the "Player" role are marked `active=True`; members with "Sub" are marked `active=False`; others are skipped. This syncs via `POST /discord` (upsert).

### Uniform Color Logic

`src/bot/utils/formatting.py::determine_color` implements shirt color clash avoidance: when playing AWAY, the team uses its primary color unless it clashes with the home team's primary or secondary, in which case it falls back to the away team's secondary, and then to `TERTIARY_COLOR` (from env).

## CI/CD

GitHub Actions (`.github/workflows/deploy.yml`) triggers on pushes to `master`, builds a multi-platform Docker image (linux/arm64 for Raspberry Pi), and pushes to `gus545/blue-lock-bot:latest` on Docker Hub. Required secrets: `DOCKER_USERNAME`, `DOCKER_PASSWORD`.

## Known Quirks

- The bot's `get_team_from_id` in `LeagueClient` calls `GET /teams` with an `id` query param, but the `/teams` router only accepts a `name` query param — the `id` param is silently ignored, returning all teams. When `team_id` is `None` it falls back to matching by `TEAM_NAME`, which works correctly.
- The bot module must be run from inside `src/bot/` (not the repo root) because its imports are relative to that directory (`from main import LeagueBot`, `from services.api import LeagueClient`).
- `TERTIARY COLOR` in `formatting.py` has a space in the env var name (`os.getenv("TERTIARY COLOR")`), which will never resolve — this is a bug; the correct var name should be `TERTIARY_COLOR` with an underscore (as documented in `.env` and the README).
