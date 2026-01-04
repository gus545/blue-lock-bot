import discord
from utils.formatting import format_date
from utils.embeds import update_attendance_embed
from services.api import LeagueClient


class AttendanceView(discord.ui.View):
    def __init__(self, api: LeagueClient):
        super().__init__(timeout=None)
        self.api = api

    async def update_embed(self, interaction: discord.Interaction, status: str):
        """
        Helper function to parse the embed, move the user to the correct list, and edit the message.
        """
        user = interaction.user.mention

        embed = interaction.message.embeds[0]

        game_id = embed.footer.text  # Assuming game_id is stored in the footer

        if not game_id:
            return await interaction.followup.send("Game not found.")

        attendance_stats = await self.api.update_match_attendance(
            game_id, str(interaction.user.id), status
        )
        embed = update_attendance_embed(embed, attendance_stats)

        await interaction.edit_original_response(embed=embed)

    @discord.ui.button(
        label="IN ✅", style=discord.ButtonStyle.green, custom_id="attendance:in"
    )
    async def btn_in(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await self.update_embed(interaction, "IN")

    @discord.ui.button(
        label="OUT ❌", style=discord.ButtonStyle.red, custom_id="attendance:out"
    )
    async def btn_out(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await interaction.response.defer()
        await self.update_embed(interaction, "OUT")

    @discord.ui.button(
        label="MAYBE ❔", style=discord.ButtonStyle.grey, custom_id="attendance:maybe"
    )
    async def btn_maybe(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await interaction.response.defer()
        await self.update_embed(interaction, "MAYBE")
