import mss
import numpy as np
from src.bot.config import CAPTURE_REGION


def get_primary_monitor() -> dict:
    """
    Liefert den Hauptmonitor. In Windows liegt dieser immer bei (0, 0) –
    das nutzen wir, statt blind monitors[1] zu nehmen (das kann ein
    Nebenmonitor sein, je nach Anordnung).
    """
    with mss.mss() as sct:
        for mon in sct.monitors[1:]:
            if mon["left"] == 0 and mon["top"] == 0:
                return mon
        return sct.monitors[1]  # Fallback


def grab_region(region: dict) -> np.ndarray:
    """
    Erfasst eine Region, die RELATIV zum Hauptmonitor gespeichert ist.
    Die relative Lage wird gegen die aktuelle Hauptmonitor-Position aufgelöst,
    damit das Bild bei geänderter Monitor-Anordnung trotzdem stimmt.
    """
    mon = get_primary_monitor()
    absolute = {
        "left":   region["left"] + mon["left"],
        "top":    region["top"] + mon["top"],
        "width":  region["width"],
        "height": region["height"],
    }
    with mss.mss() as sct:
        raw = sct.grab(absolute)
        return np.array(raw)[:, :, :3]  # BGRA → BGR


def take_screenshot() -> np.ndarray:
    """Nimmt einen Screenshot des konfigurierten Log-Bereichs."""
    return grab_region(CAPTURE_REGION)
