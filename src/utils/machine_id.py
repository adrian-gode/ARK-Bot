"""
Berechnet eine stabile Hardware-ID für die Maschinen-Bindung.

Kombiniert die Windows-MachineGuid (aus der Registry), die MAC-Adresse und
den Hostnamen zu einem SHA-256-Hash. Bleibt über Neustarts/Updates stabil,
ändert sich aber auf einem anderen PC.
"""

import hashlib
import platform
import uuid


def _windows_machine_guid() -> str:
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
        )
        value, _ = winreg.QueryValueEx(key, "MachineGuid")
        winreg.CloseKey(key)
        return str(value)
    except Exception:
        return ""


def get_machine_id() -> str:
    """Gibt eine stabile, anonyme Hardware-ID (32 Hex-Zeichen) zurück."""
    parts = [
        _windows_machine_guid(),
        str(uuid.getnode()),   # MAC-Adresse
        platform.node(),       # Hostname
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
