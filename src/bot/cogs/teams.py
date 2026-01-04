import discord
from discord import app_commands
from discord.ext import commands
import os
from utils.embeds import create_game_embed, create_stat_embed
from main import LeagueBot

TEAM_DIV = int(os.getenv("TEAM_DIV", 6))


class Teams(commands.Cog):
    def __init__(self, bot: LeagueBot):
        self.bot = bot

    @app_commands.command(name="stats", description="Get stats for a team")
    async def stats(self, interaction: discord.Interaction, team_id: int = None):
        await interaction.response.defer()

        team_data = await self.bot.api.get_team_from_id(team_id=team_id)

        if not team_data:
            await interaction.followup.send("No team found", ephemeral=True)
            return
        team_id = team_data.get("id")
        stats = await self.bot.api.get_team_stats(team_id=team_id)

        embed = create_stat_embed(
            stats, title=f"Stats for team {team_data.get('name','N/A')}"
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="standings", description="Get standings for a division")
    async def standings(self, interaction: discord.Interaction, div: int = TEAM_DIV):
        await interaction.response.defer()

        standings_data = await self.bot.api.get_standings(div=div)

        if not standings_data:
            await interaction.followup.send(
                f"No standings found for division {div}", ephemeral=True
            )
            return
        embed = discord.Embed(
            title=f"Standings for Division {div}", color=discord.Color.blue()
        )

        for i, team in enumerate(standings_data):
            embed.add_field(
                name=f"{i+1}. {team.get('name')}",
                value=f"Points: {team.get('stats', {}).get('points', 0)} | GD: {team.get('stats', {}).get('goal_difference', 0)}",
                inline=False,
            )

        await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Teams(bot))
