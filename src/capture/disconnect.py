"""
Disconnect-Erkennung via Template-Matching.

Vergleicht eine konfigurierte Bildschirmregion (das Hauptmenü-Referenzelement)
mit einem zuvor aufgenommenen Referenzbild. Hohe Übereinstimmung → der Spieler
ist im Hauptmenü (= rausgeflogen).

Wichtig: Config-Werte werden bei JEDEM Aufruf frisch gelesen (über das config-
Modul), damit Änderungen nach dem Setup ohne Neustart greifen.
"""

import os
import cv2
import numpy as np
import mss

from src.bot import config


def is_configured() -> bool:
    """True, wenn ein Referenzbild + gültige Region vorhanden sind."""
    return (
        config.MENU_REGION["width"] > 0
        and config.MENU_REGION["height"] > 0
        and os.path.exists(config.MENU_REFERENCE_PATH)
    )


def _grab_menu_region() -> np.ndarray:
    with mss.mss() as sct:
        raw = sct.grab(config.MENU_REGION)
        return np.array(raw)[:, :, :3]  # BGRA → BGR


def match_score() -> float:
    """
    Gibt die Übereinstimmung (0..1) zwischen Live-Region und Referenzbild zurück.
    -1.0 wenn nicht konfiguriert oder bei Fehler.
    """
    if not is_configured():
        return -1.0

    reference = cv2.imread(config.MENU_REFERENCE_PATH)
    if reference is None:
        return -1.0

    live = _grab_menu_region()

    # Größen angleichen (falls minimal abweichend)
    if live.shape != reference.shape:
        reference = cv2.resize(reference, (live.shape[1], live.shape[0]))

    result = cv2.matchTemplate(live, reference, cv2.TM_CCOEFF_NORMED)
    return float(result.max())


def is_at_main_menu() -> bool:
    """True, wenn die Region dem Hauptmenü-Referenzbild stark ähnelt."""
    score = match_score()
    return score >= config.DISCONNECT_THRESHOLD
