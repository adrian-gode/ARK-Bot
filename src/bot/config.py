import os
from dotenv import load_dotenv
from src.utils.paths import app_dir

load_dotenv(os.path.join(app_dir(), ".env"))

# Hinweis: Das Discord-Token wird NICHT mehr lokal gespeichert.
# Es kommt zur Laufzeit vom Aktivierungsserver (siehe src/bot/activation.py).
DISCORD_CHANNEL_ID: int = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
DISCORD_CHANNEL_ID_2: int = int(os.getenv("DISCORD_CHANNEL_ID_2", "0"))

SCREENSHOT_INTERVAL: int = int(os.getenv("SCREENSHOT_INTERVAL", "10"))

CAPTURE_REGION = {
    "left":   int(os.getenv("CAPTURE_LEFT",   "640")),
    "top":    int(os.getenv("CAPTURE_TOP",    "0")),
    "width":  int(os.getenv("CAPTURE_WIDTH",  "640")),
    "height": int(os.getenv("CAPTURE_HEIGHT", "1440")),
}

TESSERACT_PATH: str = os.getenv("TESSERACT_PATH", "")

# ── Disconnect-Erkennung ──
# Region des Hauptmenü-Referenzelements (vom Disconnect-Setup gesetzt)
MENU_REGION = {
    "left":   int(os.getenv("MENU_LEFT",   "0")),
    "top":    int(os.getenv("MENU_TOP",    "0")),
    "width":  int(os.getenv("MENU_WIDTH",  "0")),
    "height": int(os.getenv("MENU_HEIGHT", "0")),
}
# Referenzbild liegt neben der .env
MENU_REFERENCE_PATH = os.path.join(app_dir(), "menu_ref.png")
# Übereinstimmungs-Schwelle (0..1); höher = strenger.
# Praxiswerte: im Spiel ~0.0, im Hauptmenü ~0.8 → 0.6 trennt sicher.
DISCONNECT_THRESHOLD = float(os.getenv("DISCONNECT_THRESHOLD", "0.6"))
# Wen bei Disconnect anpingen (Discord User-ID); leer = aus
DISCONNECT_PING_USER_ID: str = os.getenv("DISCONNECT_PING_USER_ID", "").strip()

# Ping-Regeln: Keyword (lowercase) → Rollen-ID
# Keyword muss im Log-Inhalt enthalten sein um den Ping auszulösen.
# Anführungszeichen werden vor dem Vergleich zu ' normalisiert (siehe discord_bot).
# Nur das schließende ' + " was" wird gematcht, da OCR das öffnende Quote oft falsch liest.
PING_RULES: list[tuple[str, int]] = [
    ("metal foundation' was",            int(os.getenv("PING_ROLE_STRUCTURE", "0"))),
    ("tek foundation' was",              int(os.getenv("PING_ROLE_STRUCTURE", "0"))),
    ("metal gateway' was",               int(os.getenv("PING_ROLE_STRUCTURE", "0"))),
    ("tek gateway' was",                 int(os.getenv("PING_ROLE_STRUCTURE", "0"))),
    ("metal small cliff platform' was",  int(os.getenv("PING_ROLE_STRUCTURE", "0"))),
    ("turret' was",                      int(os.getenv("PING_ROLE_STRUCTURE", "0"))),
]
