import aiohttp
from typing import List, Optional, Dict, Any
import datetime
import os

TEAM_NAME = os.getenv("TEAM_NAME")


class LeagueClient:
    def __init__(self, session: aiohttp.ClientSession, base_url: str):
        self.session = session
        self.base_url = base_url

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
    ):
        url = f"{self.base_url}{endpoint}"
        try:
            async with self.session.request(
                method, url, json=data, params=params
            ) as resp:
                if resp.status == 200:
                    return await resp.json()
                elif resp.status == 404:
                    print(f"⚠️ 404 Not Found: {url}")
                    return None
                else:
                    print(f"❌ API Error {resp.status}: {await resp.text()}")
                    return None
        except Exception as e:
            print(
                f"💥 Connection Error: {e}, for {url} with params {params} and data {data}"
            )
            return None

    async def get_latest_games(self, team_id: int, limit: int = 5) -> List[Dict]:

        team = await self.get_team_from_id(team_id=team_id)
        if not team:
            return None

        params = {
            "team_id": team["id"],
            "limit": limit,
            "sort_by": "-date",
            "date": "-" + datetime.datetime.now().isoformat(),
        }

        games = await self._request("GET", "/games", params=params)

        return {"team": team, "games": games}

    async def get_upcoming_games(
        self, team_id: int = None, limit: int = 3
    ) -> List[Dict]:

        team = await self.get_team_from_id(team_id=team_id)
        if not team:
            return None
        params = {
            "team_id": team["id"],
            "limit": limit,
            "sort_by": "date",
            "date": datetime.datetime.now().isoformat(),
        }

        games = await self._request("GET", "/games", params=params)

        return {"team": team, "games": games}

    async def get_team_from_id(self, team_id: int):
        if not team_id:
            return await self._request("GET", "/teams", params={"name": TEAM_NAME})

        return await self._request("GET", "/teams", params={"id": team_id})

    async def sync_players(self, players: List[Dict]):

        existing_players = await self._request("GET", "/discord")

        existing_ids = [player["discord_id"] for player in existing_players]

        for player in players:
            if player["discord_id"] not in existing_ids:
                await self._request(
                    "PATCH",
                    "/discord/active",
                    data={"discord_id": player["discord_id"], "active": False},
                )

        await self._request("POST", "/discord", data=players)

        return await self._request("GET", "/discord")

    async def update_match_attendance(self, game_id: str, discord_id: str, status: str):

        response = await self._request(
            "PUT",
            f"/games/{game_id}/attendance",
            data={"discord_id": discord_id, "status": status},
        )

        return response

    async def init_match_attendance(self, game_id: str) -> dict[str, List[str]]:

        response = await self._request("POST", f"/games/{game_id}/attendance/init")

        return response

    async def get_team_stats(self, team_id: int):
        return await self._request("GET", f"/teams/{team_id}/stats")

    async def get_standings(self, div: int):
        return await self._request("GET", f"/teams/standings/{div}")
