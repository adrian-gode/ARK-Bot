import discord
from discord.ext import tasks
from src.bot.config import DISCORD_TOKEN, DISCORD_CHANNEL_ID, DISCORD_CHANNEL_ID_2, SCREENSHOT_INTERVAL, PING_RULES
from src.capture.screenshot import take_screenshot
from src.capture.ocr import extract_text
from src.utils.log_parser import LogEntry, parse_log_lines

intents = discord.Intents.default()
client = discord.Client(intents=intents)

# Alle jemals gesehenen (day, time)-Keys – überlebt auch wenn Einträge aus dem Bild scrollen
_seen_keys: set[tuple[str, str]] = set()
_log_channel: discord.TextChannel | None = None
_log_channel_2: discord.TextChannel | None = None


def _embed_color(content: str) -> discord.Color:
    """Bestimmt die Embed-Farbe anhand des Log-Inhalts (wie im Spiel)."""
    c = content.lower()
    if "was killed" in c or "was destroyed" in c:
        return discord.Color.red()
    if "claimed" in c or "tribe killed" in c:
        return discord.Color.from_rgb(255, 105, 180)  # Pink
    if "demolished" in c:
        return discord.Color.yellow()
    if "froze" in c:
        return discord.Color.greyple()
    return discord.Color.greyple()


def get_ping(content: str) -> str | None:
    """Gibt eine Rollen-Mention zurück wenn der Inhalt eine Ping-Regel trifft."""
    c = content.lower()
    for keyword, role_id in PING_RULES:
        if keyword in c:
            if role_id:
                return f"<@&{role_id}>"
            else:
                print(f"[PING] Keyword getroffen aber keine Rollen-ID gesetzt")
    return None


def build_embed(entry: LogEntry) -> discord.Embed:
    embed = discord.Embed(
        description=entry.content,
        color=_embed_color(entry.content),
    )
    embed.set_author(name=f"Day {entry.day}  •  {entry.time}")
    return embed


@client.event
async def on_ready():
    global _log_channel, _log_channel_2
    _log_channel = client.get_channel(DISCORD_CHANNEL_ID)
    _log_channel_2 = client.get_channel(DISCORD_CHANNEL_ID_2) if DISCORD_CHANNEL_ID_2 else None

    if _log_channel is None:
        print(f"[FEHLER] Channel 1 mit ID {DISCORD_CHANNEL_ID} nicht gefunden!")
    else:
        print(f"[OK] Eingeloggt als {client.user} | Channel 1: #{_log_channel.name}")

    if _log_channel_2:
        print(f"[OK] Channel 2: #{_log_channel_2.name}")
    elif DISCORD_CHANNEL_ID_2:
        print(f"[FEHLER] Channel 2 mit ID {DISCORD_CHANNEL_ID_2} nicht gefunden!")

    scan_logs.change_interval(seconds=SCREENSHOT_INTERVAL)
    scan_logs.start()


@tasks.loop(seconds=10)
async def scan_logs():
    global _seen_keys, _log_channel

    if _log_channel is None:
        return

    try:
        img = take_screenshot()
        raw_text = extract_text(img)
        current_entries = parse_log_lines(raw_text)

        new_entries = [
            e for e in current_entries
            if (e.day, e.time) not in _seen_keys
        ]
        # Älteste zuerst posten (current ist neuester→ältester, also umkehren)
        for entry in reversed(new_entries):
            embed = build_embed(entry)
            ping = get_ping(entry.content)
            await _log_channel.send(content=ping, embed=embed)
            if _log_channel_2:
                await _log_channel_2.send(content=ping, embed=embed)
            _seen_keys.add((entry.day, entry.time))
            print(f"[LOG] Day {entry.day}, {entry.time}: {entry.content}")

    except Exception as e:
        print(f"[FEHLER] Scan-Loop: {e}")


@scan_logs.before_loop
async def before_scan():
    await client.wait_until_ready()


def run():
    client.run(DISCORD_TOKEN)
