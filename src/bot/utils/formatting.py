import datetime
import webcolors
import discord
import os

TERTIARY_COLOR = os.getenv("TERTIARY COLOR")


def format_date(date_str):
    """
    Takes date in form 'yyyy-mm-ddT%H:%M:%SZ' and returns a formatted string for Discord.
    """
    if date_str:
        try:
            dt = datetime.datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            timestamp = int(dt.timestamp())
            formatted_date = f"<t:{timestamp}:f> (<t:{timestamp}:R>)"

        except ValueError:
            formatted_date = "Invalid Date"
    else:
        formatted_date = "TBD"

    return formatted_date


def safe_get(data, key, default="N/A"):
    """
    Safely gets a value.
    If value is None, returns default.
    If value is 0 (score), returns 0.
    """
    val = data.get(key)
    if val is None:
        return default
    return val


def get_discord_color(color_str: str):
    clean_str = color_str.lower().strip().replace(" ", "")

    hex_str = webcolors.name_to_hex(clean_str)

    return discord.Color.from_str(hex_str)


def determine_color(side: str, homeTeam: dict, awayTeam: dict):
    if side == "HOME":
        return homeTeam["primary_color"]
    elif side == "AWAY":
        if (
            homeTeam["primary_color"] == awayTeam["primary_color"]
            or homeTeam["secondary_color"] == awayTeam["primary_color"]
        ):
            if (
                homeTeam["primary_color"] == awayTeam["secondary_color"]
                or homeTeam["secondary_color"] == awayTeam["secondary_color"]
            ):
                return TERTIARY_COLOR
            else:
                return awayTeam["secondary_color"]
        else:
            return awayTeam["primary_color"]
    else:
        raise ValueError("Invalid side.")


def get_attendee_str(attendee_list: list):
    out = ""
    for attendee in attendee_list:
        out += (
            f"{attendee['nickname']}"
            if attendee["nickname"]
            else f"{attendee['username']}"
        )
        out += "\n"
    out += "**Total: **" + str(len(attendee_list))
    return out
