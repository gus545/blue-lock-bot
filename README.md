# Blue Lock Bot

A Discord bot for managing soccer league schedules, standings, game results, and player attendance tracking. Built for the Ottawa Footy Sevens league, it stores data in a PostgreSQL database, provides a REST API, and offers Discord commands for players to check games, stats, standings, and RSVP for matches.

## Features

- **Game Management** - View upcoming and completed games with scores
- **Team Stats** - Track wins, losses, draws, goals, and points
- **League Standings** - View division standings tables
- **Attendance Tracking** - RSVP system with Discord buttons (IN/OUT/MAYBE)
- **Smart Uniform Colors** - Automatically determines team colors to avoid clashes

## Architecture

The project uses a two-tier architecture:

```
┌─────────────────┐     ┌─────────────────┐
│   Discord Bot   │────▶│   FastAPI API   │
│   (discord.py)  │     │    (port 8000)  │
└─────────────────┘     └────────┬────────┘
                                 │
                        ┌────────▼────────┐
                        │   PostgreSQL    │
                        │    Database     │
                        └─────────────────┘
```

## Project Structure

```
src/
├── app/                    # FastAPI REST API
│   ├── main.py            # App initialization
│   ├── db.py              # Database connection
│   ├── db_models.py       # SQLAlchemy models
│   ├── models.py          # Pydantic schemas
│   ├── routers/           # API endpoints
│   └── services/          # Business logic
│
└── bot/                    # Discord Bot
    ├── main.py            # Bot initialization
    ├── cogs/              # Bot commands
    ├── views/             # Discord UI components
    └── utils/             # Formatting helpers
```

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy (async), Alembic
- **Database**: PostgreSQL 15
- **Discord**: discord.py
- **Deployment**: Docker, Docker Compose

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Discord Bot Token ([Discord Developer Portal](https://discord.com/developers/applications))

### Environment Variables

Create a `.env` file in the project root:

```env
# Database
DB_URL=postgresql+asyncpg://user:password@db:5432/leaguedb

# Discord Bot
BOT_TOKEN=your_discord_bot_token
TEAM_NAME=Your Team Name
SERVER_ID=your_discord_server_id
TEAM_DIV=6
ANNOUNCEMENT_CHANNEL_ID=channel_id_for_announcements
TERTIARY_COLOR=color_name

# API
BASE_API_URL=http://api:8000
```

### Running with Docker

**Development:**
```bash
docker-compose -f docker-compose.dev.yml up
```

**Production:**
```bash
docker-compose up -d
```

### Manual Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn src.app.main:app --host 0.0.0.0 --port 8000

# Start the bot (in a separate terminal)
python -m src.bot.main
```

## Discord Commands

| Command | Description |
|---------|-------------|
| `/upcoming [team_id] [limit]` | Show upcoming scheduled games |
| `/latest [team_id] [limit]` | Show recent completed games |
| `/stats [team_id]` | Show team stats (W/L/D, goals, points) |
| `/standings [div]` | Show league standings for a division |
| `/attendance` | Post attendance RSVP message (owner only) |
| `/sync` | Sync Discord server roles to database |

## API Endpoints

### Games
- `GET /games` - List games (supports filtering and sorting)
- `POST /games` - Create/upsert a game
- `GET /games/{source_id}` - Get a specific game
- `GET /games/{id}/attendance` - Get attendance for a game
- `POST /games/{id}/attendance/init` - Initialize attendance tracking
- `PUT /games/{id}/attendance` - Update attendance status

### Teams
- `GET /teams` - List all teams
- `POST /teams` - Create a team
- `GET /teams/{id}` - Get a specific team
- `GET /teams/{id}/stats` - Get team statistics
- `GET /teams/standings/{div}` - Get division standings

### Discord Users
- `GET /discord` - List Discord users
- `POST /discord` - Create a Discord user
- `POST /discord/sync` - Sync full roster from Discord
- `PATCH /discord/active` - Update user active status

## Database Schema

```
teams
├── id (PK)
├── name
├── primary_color
├── secondary_color
├── shirt_style
└── div

games
├── id (PK)
├── source_id (unique)
├── home_team_id (FK)
├── away_team_id (FK)
├── date
├── location
├── home_score
├── away_score
└── info

discord_users
├── id (PK)
├── discord_id (unique)
├── username
├── nickname
└── active

attendances
├── game_id (PK, FK)
├── user_id (PK, FK)
├── status (IN/OUT/MAYBE/PENDING)
├── created_at
└── updated_at
```

## Deployment

The project includes GitHub Actions CI/CD that builds multi-platform Docker images (including ARM64 for Raspberry Pi) and pushes to Docker Hub.

**Required GitHub Secrets:**
- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`

## License

MIT
