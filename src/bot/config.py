import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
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
