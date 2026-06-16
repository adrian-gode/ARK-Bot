"""
Pfad-Helfer, die sowohl im normalen Python-Lauf als auch in der
PyInstaller-Exe funktionieren.
"""

import os
import sys


def is_frozen() -> bool:
    """True, wenn die App als PyInstaller-Exe läuft."""
    return getattr(sys, "frozen", False)


def app_dir() -> str:
    """
    Verzeichnis der Anwendung – dort liegt die .env.
    Exe: Ordner der .exe. Dev: aktuelles Arbeitsverzeichnis.
    """
    if is_frozen():
        return os.path.dirname(sys.executable)
    return os.getcwd()


def resource_path(rel: str) -> str:
    """
    Pfad zu gebündelten Ressourcen (z.B. das mitgelieferte Tesseract).
    Exe: entpackt unter sys._MEIPASS. Dev: relativ zum Projekt.
    """
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, rel)
