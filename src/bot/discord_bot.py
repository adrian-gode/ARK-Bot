import asyncio
import discord
from discord.ext import tasks
from src.bot.config import DISCORD_TOKEN, DISCORD_CHANNEL_ID, SCREENSHOT_INTERVAL
from src.capture.screenshot import take_screenshot
from src.capture.ocr import extract_text
from src.utils.log_parser import parse_log_lines, find_new_entries

intents = discord.Intents.default()
client = discord.Client(intents=intents)

_previous_log_lines: list[str] = []
_log_channel: discord.TextChannel | None = None


@client.event
async def on_ready():
    global _log_channel
    _log_channel = client.get_channel(DISCORD_CHANNEL_ID)

    if _log_channel is None:
        print(f"[FEHLER] Channel mit ID {DISCORD_CHANNEL_ID} nicht gefunden!")
    else:
        print(f"[OK] Eingeloggt als {client.user} | Channel: #{_log_channel.name}")

    scan_logs.change_interval(seconds=SCREENSHOT_INTERVAL)
    scan_logs.start()


@tasks.loop(seconds=10)
async def scan_logs():
    global _previous_log_lines, _log_channel

    if _log_channel is None:
        return

    try:
        img = take_screenshot()
        raw_text = extract_text(img)
        current_lines = parse_log_lines(raw_text)
        new_entries = find_new_entries(_previous_log_lines, current_lines)

        for entry in new_entries:
            await _log_channel.send(f"📋 {entry}")
            print(f"[LOG] {entry}")

        _previous_log_lines = current_lines

    except Exception as e:
        print(f"[FEHLER] Scan-Loop: {e}")


@scan_logs.before_loop
async def before_scan():
    await client.wait_until_ready()


def run():
    client.run(DISCORD_TOKEN)
