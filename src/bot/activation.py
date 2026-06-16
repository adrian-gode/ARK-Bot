"""
Client-seitige Aktivierung gegen den Cloud-Server.

Schickt Key + Maschinen-ID an den Server und erhält bei Erfolg das
Discord-Token zurück. Das Token wird NUR im Arbeitsspeicher gehalten.
"""

import requests

from src.utils.machine_id import get_machine_id

# Live-Aktivierungsserver (Render)
ACTIVATION_SERVER_URL = "https://ark-bot-w30c.onrender.com"

# Render-Free-Tier schläft nach ~15 Min ein → erster Aufruf braucht ~30-50s
_TIMEOUT = 90

# Server-Fehlercodes → verständliche deutsche Meldungen
_ERROR_MESSAGES = {
    "invalid_key":          "Ungültiger Aktivierungs-Key.",
    "revoked":              "Dieser Key wurde gesperrt.",
    "wrong_machine":        "Dieser Key ist bereits an einen anderen PC gebunden.",
    "server_token_missing": "Server-Konfigurationsfehler – bitte den Betreiber kontaktieren.",
}


class ActivationError(Exception):
    """Aktivierung fehlgeschlagen – die Nachricht ist für den User gedacht."""


def activate(key: str) -> str:
    """
    Aktiviert beim Server und gibt das Discord-Token zurück.
    Wirft ActivationError mit einer benutzerfreundlichen Meldung bei Problemen.
    """
    key = key.strip().upper()
    if not key:
        raise ActivationError("Bitte einen Aktivierungs-Key eingeben.")

    machine_id = get_machine_id()

    try:
        resp = requests.post(
            f"{ACTIVATION_SERVER_URL}/activate",
            json={"key": key, "machine_id": machine_id},
            timeout=_TIMEOUT,
        )
    except requests.Timeout:
        raise ActivationError(
            "Server antwortet nicht (Timeout). Eventuell startet er gerade – "
            "bitte in einer Minute erneut versuchen."
        )
    except requests.RequestException as e:
        raise ActivationError(f"Keine Verbindung zum Server: {e}")

    if resp.status_code == 200:
        token = resp.json().get("token")
        if not token:
            raise ActivationError("Server lieferte kein Token zurück.")
        return token

    # Fehler übersetzen
    try:
        detail = resp.json().get("detail", "")
    except Exception:
        detail = resp.text
    raise ActivationError(
        _ERROR_MESSAGES.get(detail, f"Aktivierung fehlgeschlagen ({resp.status_code}).")
    )
