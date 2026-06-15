import mss
import numpy as np
from src.bot.config import CAPTURE_REGION


def take_screenshot() -> np.ndarray:
    """Nimmt einen Screenshot des konfigurierten Log-Bereichs."""
    with mss.mss() as sct:
        raw = sct.grab(CAPTURE_REGION)
        # mss liefert BGRA → in BGR konvertieren für OpenCV
        img = np.array(raw)
        return img[:, :, :3]  # Alphakanal entfernen
