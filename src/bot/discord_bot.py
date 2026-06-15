import discord
from discord.ext import tasks
from src.bot.config import DISCORD_TOKEN, DISCORD_CHANNEL_ID, SCREENSHOT_INTERVAL
from src.capture.screenshot import take_screenshot
from src.capture.ocr import extract_text
from src.utils.log_parser import LogEntry, parse_log_lines, find_new_entries

intents = discord.Intents.default()
client = discord.Client(intents=intents)

_previous_log_entries: list[LogEntry] = []
_log_channel: discord.TextChannel | None = None


def _embed_color(content: str) -> discord.Color:
    """Bestimmt die Embed-Farbe anhand des Log-Inhalts (wie im Spiel)."""
    c = content.lower()
    # Rot: eigene Tiere/Spieler wurden getötet
    if "was killed" in c or "was destroyed" in c or "died" in c:
        return discord.Color.red()
    # Pink/Magenta: Stammes-Aktionen (kills, tamed, etc.)
    if "your tribe" in c or "tribe of" in c:
        return discord.Color.from_rgb(255, 105, 180)
    # Gelb: Adminlog / Serverevents
    if "admin" in c or "cheat" in c:
        return discord.Color.yellow()
    # Standard: Grau (allgemeine Meldungen)
    return discord.Color.greyple()


def build_embed(entry: LogEntry) -> discord.Embed:
    embed = discord.Embed(
        description=entry.content,
        color=_embed_color(entry.content),
    )
    embed.set_author(name=f"Day {entry.day}  •  {entry.time}")
    return embed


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
    global _previous_log_entries, _log_channel

    if _log_channel is None:
        return

    try:
        img = take_screenshot()
        raw_text = extract_text(img)
        current_entries = parse_log_lines(raw_text)
        new_entries = find_new_entries(_previous_log_entries, current_entries)

        for entry in new_entries:
            await _log_channel.send(embed=build_embed(entry))
            print(f"[LOG] Day {entry.day}, {entry.time}: {entry.content}")

        _previous_log_entries = current_entries

    except Exception as e:
        print(f"[FEHLER] Scan-Loop: {e}")


@scan_logs.before_loop
async def before_scan():
    await client.wait_until_ready()


def run():
    client.run(DISCORD_TOKEN)
