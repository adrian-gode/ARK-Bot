import re
from typing import List

# Zeilen, die typischerweise kein echter Log-Eintrag sind (OCR-Artefakte etc.)
_NOISE_PATTERNS = [
    re.compile(r"^\s*$"),          # Leerzeilen
    re.compile(r"^[|l\[\](){}.,:;'\"`~_\-=+*#@!?%^&\\/<>]+$"),  # Nur Sonderzeichen
    re.compile(r"^\d{1,2}$"),      # Einzelne Zahlen
]

# Mindestlänge damit eine Zeile als gültiger Log-Eintrag gilt
MIN_LINE_LENGTH = 5


def is_valid_log_line(line: str) -> bool:
    line = line.strip()
    if len(line) < MIN_LINE_LENGTH:
        return False
    for pattern in _NOISE_PATTERNS:
        if pattern.match(line):
            return False
    return True


def parse_log_lines(raw_text: str) -> List[str]:
    """Filtert OCR-Rohtext zu sauberen Log-Einträgen."""
    lines = raw_text.splitlines()
    return [line.strip() for line in lines if is_valid_log_line(line)]


def find_new_entries(previous: List[str], current: List[str]) -> List[str]:
    """Gibt Einträge zurück, die in current aber nicht in previous sind."""
    prev_set = set(previous)
    # Reihenfolge beibehalten, nur neue zurückgeben
    return [line for line in current if line not in prev_set]
