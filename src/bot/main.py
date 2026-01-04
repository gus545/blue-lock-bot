import discord
import os
import aiohttp
from discord.ext import commands
from services.api import LeagueClient
from views.attendance import AttendanceView


TOKEN = os.getenv("BOT_TOKEN")
API_URL = os.getenv("BASE_API_URL", "http://localhost:8000")
TEAM_NAME = os.getenv("TEAM_NAME")
SERVER_ID = os.getenv("SERVER_ID")


intents = discord.Intents.default()
intents.message_content = True
intents.members = True


class LeagueBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.session: aiohttp.ClientSession = None
        self.api: LeagueClient = None
        self.team = TEAM_NAME

    async def setup_hook(self):
        print("--- Starting Bot Setup ---")
        self.session = aiohttp.ClientSession()

        self.api = LeagueClient(self.session, API_URL)
        print("--- API Initialized ---")

        # Load Cogs
        initial_extensions = ["cogs.games", "cogs.teams", "cogs.attendance"]
        for extension in initial_extensions:
            try:
                await self.load_extension(extension)
                print(f"Loaded extension: {extension}")
            except Exception as e:
                print(f"Failed to load extension {extension}: {e}")

        print("--- Cogs Loaded ---")

        # Load attendance view
        print("Loading Attendance view")
        self.add_view(AttendanceView(self.api))
        print("--- Attendance view loaded ---")

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")

        # Get server
        guild = discord.utils.get(self.guilds)
        if not guild:
            print(f"Error: Server with ID {SERVER_ID} not found.")
            return

        print(f"Syncing roster for {guild.name}")
        result = await self.perform_roster_sync(guild)
        print(f"  -> {result}")

    async def close(self):
        await self.session.close()
        await super().close()

    async def perform_roster_sync(self, guild):

        players = []
        player_role = discord.utils.get(guild.roles, name="Player")
        sub_role = discord.utils.get(guild.roles, name="Sub")

        if not player_role or not sub_role:
            return "Error: 'Player' or 'Sub' role not found in this guild."

        for member in guild.members:
            if member.bot:
                continue

            if member.id in players:
                print(f"Warning: Member {member.display_name} already processed.")
                continue
            player = {}
            player["discord_id"] = str(member.id)
            player["username"] = member.display_name
            if player_role in member.roles:
                player["active"] = True
                players.append(player)
            elif sub_role in member.roles:
                player["active"] = False
                players.append(player)
            else:
                print(
                    f"Warning: Member {member.display_name} does not have a 'Player' or 'Sub' role."
                )

        results = await self.api.sync_players(players)

        return results


bot = LeagueBot()


@bot.command(name="sync")
@commands.is_owner()
async def sync_commands(ctx):
    if ctx.guild:
        # Sync to the current server
        bot.tree.copy_global_to(guild=ctx.guild)
        synced = await bot.tree.sync(guild=ctx.guild)
        await ctx.send(f"Synced {len(synced)} commands to this server!")
    else:
        # Sync globally
        synced = await bot.tree.sync()
        await ctx.send(f"Synced {len(synced)} commands globally!")


if __name__ == "__main__":
    if not TOKEN:
        print("Error: DISCORD_TOKEN not found in .env")
    else:
        bot.run(TOKEN)
