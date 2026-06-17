"""
Berechnet eine stabile Hardware-ID für die Maschinen-Bindung.

Basiert auf der Windows-MachineGuid (Registry) – diese ist pro Windows-
Installation eindeutig und über Neustarts, Updates, VPNs und Netzwerk-
Adapter-Wechsel hinweg stabil.

Bewusst KEINE MAC-Adresse (uuid.getnode()) mehr: die ist unzuverlässig,
weil sie bei mehreren/virtuellen Adaptern (WLAN/LAN, VPN, VMs) wechselt
und so denselben PC fälschlich als "anderen PC" erscheinen lässt.
"""

import hashlib
import platform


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
    guid = _windows_machine_guid()
    raw = guid if guid else (platform.node() or "unknown-host")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
