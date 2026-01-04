import discord
from utils.formatting import (
    safe_get,
    format_date,
    get_discord_color,
    determine_color,
    get_attendee_str,
)
import os

TEAM_NAME = os.getenv("TEAM_NAME")


def create_game_embed(games_data, title="Games List"):
    """
    Takes a list of games objects and returns a discord.Embed
    """

    if not games_data:
        return discord.Embed(
            title=title, description="No games found", color=discord.Color.red()
        )

    embed = discord.Embed(title=title, color=discord.Color.green())

    for game in games_data:
        formatted_date = format_date(game.get("gameTime"))

        embed.add_field(
            name=f"{game.get('home_team', {}).get('name', 'Unknown')} vs {game.get('away_team', {}).get('name', 'Unknown')} | {game.get('location', 'Unknown')}",
            value=f"Score: {safe_get(game, 'home_score', 0)} - {safe_get(game, 'away_score', 0)} | {formatted_date}",
            inline=False,
        )
    return embed


def create_stat_embed(team_data, title="Stats"):
    """
    Takes a list of stats objects and returns a discord.Embed
    """
    if not team_data:
        return discord.Embed(
            title=title, description="No stats found", color=discord.Color.red()
        )

    embed = discord.Embed(title=title, color=discord.Color.green())
    embed.add_field(name="Rank", value=team_data.get("rank", "N/A"), inline=True)
    embed.add_field(name="Points", value=team_data.get("points", "N/A"), inline=True)
    embed.add_field(
        name="Played", value=team_data.get("games_played", "N/A"), inline=True
    )
    embed.add_field(name="Wins", value=team_data.get("wins", "N/A"), inline=True)
    embed.add_field(name="Losses", value=team_data.get("losses", "N/A"), inline=True)
    embed.add_field(name="Ties", value=team_data.get("ties", "N/A"), inline=True)
    embed.add_field(name="GF", value=team_data.get("goals_for", "N/A"), inline=True)
    embed.add_field(name="GA", value=team_data.get("goals_against", "N/A"), inline=True)
    embed.add_field(
        name="GD", value=team_data.get("goal_difference", "N/A"), inline=True
    )

    return embed


def create_attendance_embed(game_data, attendance_stats: dict):
    """
    Takes a game object and returns a discord.Embed
    """
    if not game_data:
        raise ValueError("Game data is empty.")

    game_data = game_data[0]
    timestamp = format_date(game_data.get("date"))
    location = game_data.get("location", "Unknown")
    home_team = game_data.get("home_team", {})
    away_team = game_data.get("away_team", {})
    game_id = game_data["id"]

    side = "HOME" if home_team.get("name", "") == TEAM_NAME else "AWAY"
    color_name = determine_color(side, home_team, away_team)
    embed_color = get_discord_color(color_name)

    color = determine_color(side, home_team, away_team)

    title = f"{home_team.get('name', 'Unkown')} VS {away_team.get('name', 'Unknown')}"
    title = title[:256]
    desc = f"**WHEN**: {timestamp}\n**WHERE**: {location}\n**OUR COLOUR**: {color.capitalize()}"

    embed = discord.Embed(
        title=title,
        description=desc,
        color=get_discord_color(color),
        url="https://www.ottawafootysevens.com/league_fixture_details.seam?fixtureId="
        + game_data["source_id"],
        timestamp=discord.utils.utcnow(),
    )
    in_str = get_attendee_str(attendance_stats["in"])
    out_str = get_attendee_str(attendance_stats["out"])
    maybe_str = get_attendee_str(attendance_stats["maybe"])
    pending_str = get_attendee_str(attendance_stats["pending"])

    embed.add_field(name="IN ✅", value=in_str, inline=True)
    embed.add_field(name="OUT ❌", value=out_str, inline=True)
    embed.add_field(name="MAYBE ❓", value=maybe_str, inline=True)
    embed.add_field(name="PENDING ⏳", value=pending_str, inline=False)

    embed.set_footer(text=game_id)
    embed.set_author(name="Click link to view game details on OFS website.")

    return embed


def update_attendance_embed(embed, attendance_stats: dict):
    in_str = get_attendee_str(attendee_list=attendance_stats["in"])
    out_str = get_attendee_str(attendee_list=attendance_stats["out"])
    maybe_str = get_attendee_str(attendee_list=attendance_stats["maybe"])
    pending_str = get_attendee_str(attendee_list=attendance_stats["pending"])

    embed.clear_fields()
    embed.add_field(name="IN ✅", value=in_str, inline=True)
    embed.add_field(name="OUT ❌", value=out_str, inline=True)
    embed.add_field(name="MAYBE ❓", value=maybe_str, inline=True)
    embed.add_field(name="PENDING ⏳", value=pending_str, inline=True)
    return embed
