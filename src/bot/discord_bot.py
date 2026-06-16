"""
Bot-Kern – sendet Tribe-Logs per Discord REST-API (KEIN Gateway).

Warum REST statt discord.Client?
Ein geteiltes Bot-Token erlaubt nur EINE aktive Gateway-Session. Mehrere
gleichzeitige Nutzer würden sich gegenseitig rauswerfen. Nachrichten senden
ist aber ein simpler HTTPS-POST und hat dieses Limit nicht.
"""

import time
import threading
import requests

from src.bot.config import (
    DISCORD_CHANNEL_ID, DISCORD_CHANNEL_ID_2,
    SCREENSHOT_INTERVAL, PING_RULES, DISCONNECT_PING_USER_ID,
)
from src.capture.screenshot import take_screenshot
from src.capture.ocr import extract_text
from src.capture import disconnect
from src.utils.log_parser import LogEntry, parse_log_lines

API_BASE = "https://discord.com/api/v10"

# Discord-Token – wird zur Laufzeit von run() gesetzt (kommt vom Aktivierungsserver)
_token: str = ""

# Embed-Farben als Integer (0xRRGGBB)
COLOR_RED    = 0xE74C3C
COLOR_PINK   = 0xFF69B4
COLOR_YELLOW = 0xF1C40F
COLOR_GREY   = 0x99AAB5
COLOR_GREEN  = 0x4ECCA3

# Alle jemals gesehenen (day, time)-Keys – überlebt auch wenn Einträge wegscrollen
_seen_keys: set[tuple[str, str]] = set()

# Signal zum sauberen Stoppen der Schleife
_stop_event = threading.Event()

# Merkt sich ob wir gerade als "disconnected" gelten (damit nur 1× gepingt wird)
_disconnected = False


def _embed_color(content: str) -> int:
    """Bestimmt die Embed-Farbe anhand des Log-Inhalts (wie im Spiel)."""
    c = content.lower()
    if "was killed" in c or "was destroyed" in c:
        return COLOR_RED
    if "claimed" in c or "tribe killed" in c:
        return COLOR_PINK
    if "demolished" in c:
        return COLOR_YELLOW
    if "froze" in c:
        return COLOR_GREY
    return COLOR_GREY


# Alle Anführungszeichen-Varianten die OCR liefern kann → einheitliches '
_QUOTE_CHARS = "‘’`´‚‛＇"


def _normalize_quotes(text: str) -> str:
    for ch in _QUOTE_CHARS:
        text = text.replace(ch, "'")
    return text


def get_ping_role(content: str) -> int | None:
    """Gibt die Rollen-ID zurück wenn der Inhalt eine Ping-Regel trifft."""
    c = _normalize_quotes(content.lower())
    for keyword, role_id in PING_RULES:
        if keyword in c:
            if role_id:
                return role_id
            else:
                print("[PING] Keyword getroffen aber keine Rollen-ID gesetzt")
    return None


def build_embed(entry: LogEntry) -> dict:
    """Baut das Embed als JSON-Dict für die REST-API."""
    return {
        "description": entry.content,
        "color": _embed_color(entry.content),
        "author": {"name": f"Day {entry.day}  •  {entry.time}"},
    }


def _post_message(channel_id: int, embed: dict,
                  ping_role: int | None = None,
                  ping_user: str | None = None) -> None:
    """Sendet eine Nachricht per REST-API an einen Channel (mit 429-Handling)."""
    url = f"{API_BASE}/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {_token}",
        "Content-Type": "application/json",
    }
    payload: dict = {"embeds": [embed]}

    if ping_user and str(ping_user).isdigit():
        payload["content"] = f"<@{ping_user}>"
        payload["allowed_mentions"] = {"users": [str(ping_user)]}
    elif ping_user:
        # Keine gültige numerische ID → Nachricht trotzdem senden, aber ohne Ping
        print(f"[WARN] Disconnect-Ping-ID '{ping_user}' ist keine gültige Discord-User-ID (nur Zahlen!)")
        payload["allowed_mentions"] = {"parse": []}
    elif ping_role:
        payload["content"] = f"<@&{ping_role}>"
        # Explizite Rollen-ID = erzwingt den Ping zuverlässig
        payload["allowed_mentions"] = {"roles": [str(ping_role)]}
    else:
        # Keine Pings erlauben wenn keine Regel greift
        payload["allowed_mentions"] = {"parse": []}

    for _ in range(3):  # max. 3 Versuche bei Rate-Limit
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        if resp.status_code == 429:  # Rate-Limit
            retry_after = resp.json().get("retry_after", 1)
            print(f"[WARN] Rate-Limit, warte {retry_after}s")
            time.sleep(retry_after)
            continue
        if resp.status_code >= 400:
            print(f"[FEHLER] Discord API {resp.status_code}: {resp.text}")
        return resp.status_code
    return None


def _post_status(text: str, color: int) -> None:
    """Sendet eine kleine Status-Nachricht (Start/Stopp) an die Channels."""
    embed = {"description": text, "color": color}
    _post_message(DISCORD_CHANNEL_ID, embed)
    if DISCORD_CHANNEL_ID_2:
        _post_message(DISCORD_CHANNEL_ID_2, embed)


# Zähler für aufeinanderfolgende Menü-Erkennungen (Entprellung gegen Fehlalarme)
_menu_hits = 0
_MENU_HITS_REQUIRED = 2


def _check_disconnect() -> None:
    """Prüft ob der Spieler im Hauptmenü ist (= Disconnect) und pingt einmalig."""
    global _disconnected, _menu_hits

    if not DISCONNECT_PING_USER_ID or not disconnect.is_configured():
        return

    score = disconnect.match_score()
    print(f"[DISCONNECT] Menü-Übereinstimmung: {score:.2f} (Schwelle {disconnect.config.DISCONNECT_THRESHOLD})")
    at_menu = score >= disconnect.config.DISCONNECT_THRESHOLD

    if at_menu:
        if not _disconnected:
            _menu_hits += 1
            if _menu_hits >= _MENU_HITS_REQUIRED:
                _disconnected = True
                dc_embed = {
                    "description": "⚠️ **Du wurdest vom Server getrennt!** (Hauptmenü erkannt)",
                    "color": COLOR_RED,
                }
                status = _post_message(DISCORD_CHANNEL_ID, dc_embed, ping_user=DISCONNECT_PING_USER_ID)
                if DISCORD_CHANNEL_ID_2:
                    _post_message(DISCORD_CHANNEL_ID_2, dc_embed, ping_user=DISCONNECT_PING_USER_ID)
                print(f"[DISCONNECT] Hauptmenü erkannt – Nachricht gesendet (Status {status}).")
    else:
        # Wieder im Spiel → Zustand zurücksetzen, nächster Disconnect pingt erneut
        _menu_hits = 0
        _disconnected = False


def _scan_once() -> None:
    """Ein Durchlauf: Screenshot → OCR → neue Einträge posten."""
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
        ping_role = get_ping_role(entry.content)
        _post_message(DISCORD_CHANNEL_ID, embed, ping_role)
        if DISCORD_CHANNEL_ID_2:
            _post_message(DISCORD_CHANNEL_ID_2, embed, ping_role)
        _seen_keys.add((entry.day, entry.time))
        print(f"[LOG] Day {entry.day}, {entry.time}: {entry.content}")


def _sleep_interruptible(seconds: float) -> None:
    """Schläft, reagiert aber schnell auf das Stopp-Signal."""
    _stop_event.wait(timeout=seconds)


def run(token: str) -> None:
    """Blockierende Hauptschleife (läuft im GUI-Worker-Thread).

    token: das vom Aktivierungsserver erhaltene Discord-Bot-Token.
    """
    global _token
    _token = token
    _stop_event.clear()

    if not _token:
        print("[FEHLER] Kein Token vorhanden (Aktivierung fehlgeschlagen)!")
        return
    if not DISCORD_CHANNEL_ID:
        print("[FEHLER] Keine Channel-ID gesetzt!")
        return

    print(f"[OK] Bot gestartet | Channel: {DISCORD_CHANNEL_ID} | Intervall: {SCREENSHOT_INTERVAL}s")
    _post_status("🟢 **Log-Monitor start**", COLOR_GREEN)

    while not _stop_event.is_set():
        try:
            _scan_once()
            _check_disconnect()
        except Exception as e:
            print(f"[FEHLER] Scan-Loop: {e}")
        _sleep_interruptible(SCREENSHOT_INTERVAL)

    _post_status("🔴 **Log-Monitor stopped**", COLOR_RED)
    print("[INFO] Bot-Schleife beendet.")


def stop() -> None:
    """Signalisiert der Schleife, sich zu beenden."""
    _stop_event.set()
