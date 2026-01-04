import discord
from discord.ext import commands, tasks
from datetime import datetime, timedelta
from services.api import LeagueClient
import webcolors
import os
from discord import app_commands
from utils.embeds import create_attendance_embed
from main import LeagueBot


ANNOUNCEMENT_CHANNEL_ID = os.getenv("ANNOUNCEMENT_CHANNEL_ID", None)


from views.attendance import AttendanceView


def get_discord_color(color_name: str):

    try:
        clean_name = color_name.lower().replace(" ", "")

        hex_str = webcolors.name_to_hex(clean_name)

        return discord.Color.from_str(hex_str)

    except ValueError:
        print(f"Color {color_name} not found.")
        return discord.Color.default()


class Attendance(commands.Cog):
    def __init__(self, bot: LeagueBot):
        self.bot = bot
        self.api = bot.api
        self.channel = ANNOUNCEMENT_CHANNEL_ID

    @app_commands.command(
        name="attendance", description="Publish attendance for a match"
    )
    @commands.is_owner()
    async def publish_attendance(self, interaction: discord.Interaction):
        await interaction.response.defer()

        match_data = await self.api.get_upcoming_games(limit=1)
        if not match_data or not match_data.get("games"):
            await interaction.followup.send("No games found", ephemeral=True)
            return

        attendance_stats = await self.api.init_match_attendance(
            match_data.get("games")[0].get("id")
        )
        embed = create_attendance_embed(match_data.get("games"), attendance_stats)
        view = AttendanceView(self.api)

        player_role = discord.utils.get(interaction.guild.roles, name="Player")
        await interaction.followup.send(
            content=player_role.mention,
            embed=embed,
            view=view,
            allowed_mentions=discord.AllowedMentions(roles=True),
        )


async def setup(bot):
    await bot.add_cog(Attendance(bot))
