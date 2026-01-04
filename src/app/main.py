from fastapi import FastAPI, Request, Depends
from .routers import games, teams, discord
import json

app = FastAPI()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    print(f"Incoming request: {request.method} {request.url}")
    print("Headers:", request.headers)
    try:
        body = await request.json()
        print("Body:", body)
    except json.JSONDecodeError:
        print("Body: JSON decode error")
    response = await call_next(request)
    return response


app.include_router(games.router, tags=["Games & Attendance"])
app.include_router(teams.router, tags=["Teams"])
app.include_router(discord.router, tags=["Discord"])

# @app.delete("/wipe_database")
# async def wipe_database():
#     """
#     Deletes all games and teams from the database.
#     """
#     await db.game.delete_many()
#     await db.team.delete_many()
#     return {"message": "Database wiped"}
