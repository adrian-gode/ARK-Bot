import re
from typing import List, Optional
from dataclasses import dataclass

# Passt auf: "Day 42, 14:23:05: ..."
# Toleriert OCR-Fehler: Punkt/Leerzeichen statt Doppelpunkt in der Uhrzeit
_LOG_PATTERN = re.compile(
    r"^Day\s+(\d+)[,.]?\s*(\d{1,2}[:.\s]\d{2}[:.\s]\d{2})\s*:\s*(.+)$",
    re.IGNORECASE
)

# Zum Aufteilen von zusammengewachsenen Einträgen im OCR-Text
_DAY_SPLIT = re.compile(r"(?=Day\s+\d+)", re.IGNORECASE)

_NOISE_PATTERNS = [
    re.compile(r"^\s*$"),
    re.compile(r"^[|l\[\](){}.,:;'\"`~_\-=+*#@!?%^&\\/<>]+$"),
    re.compile(r"^\d{1,2}$"),
]

MIN_LINE_LENGTH = 5


@dataclass
class LogEntry:
    day: str
    time: str
    content: str
    raw: str

    def __hash__(self):
        return hash(self.raw)

    def __eq__(self, other):
        return isinstance(other, LogEntry) and self.raw == other.raw


def _normalize_time(raw: str) -> str:
    """Ersetzt OCR-Fehler im Zeitformat: Punkte/Leerzeichen → Doppelpunkte."""
    return re.sub(r"[.\s]+", ":", raw.strip())


def parse_log_entry(line: str) -> Optional[LogEntry]:
    """Versucht eine Zeile als ARK-Log-Eintrag zu parsen."""
    line = line.strip()
    match = _LOG_PATTERN.match(line)
    if match:
        return LogEntry(
            day=match.group(1),
            time=_normalize_time(match.group(2)),
            content=match.group(3).strip(),
            raw=line,
        )
    return None


def _is_noise(line: str) -> bool:
    if len(line) < MIN_LINE_LENGTH:
        return True
    for pattern in _NOISE_PATTERNS:
        if pattern.match(line):
            return True
    return False


def parse_log_lines(raw_text: str) -> List[LogEntry]:
    """
    Gibt alle erkannten LogEntry-Objekte zurück.
    Trennt erst anhand von 'Day ...' damit zusammengewachsene OCR-Zeilen
    korrekt aufgeteilt werden, dann werden Fortsetzungszeilen zusammengeführt.
    """
    # Aufteilen: jeder Abschnitt beginnt mit "Day ..."
    segments = [s.strip() for s in _DAY_SPLIT.split(raw_text) if s.strip()]

    entries: List[LogEntry] = []
    for segment in segments:
        # Segment kann mehrzeilig sein → erste Zeile = Day-Zeile, Rest = Fortsetzung
        lines = [l.strip() for l in segment.splitlines() if not _is_noise(l.strip())]
        if not lines:
            continue

        entry = parse_log_entry(lines[0])
        if not entry:
            continue

        # Fortsetzungszeilen anhängen
        if len(lines) > 1:
            continuation = " ".join(lines[1:])
            entry = LogEntry(
                day=entry.day,
                time=entry.time,
                content=f"{entry.content} {continuation}",
                raw=f"{entry.raw} {continuation}",
            )

        entries.append(entry)

    return entries


def find_new_entries(previous: List[LogEntry], current: List[LogEntry]) -> List[LogEntry]:
    """
    Gibt neue Einträge zurück (in current aber nicht in previous).
    Vergleicht per Day+Zeit als eindeutigem Schlüssel, toleriert OCR-Rauschen im Inhalt.
    Gibt Einträge in chronologischer Reihenfolge zurück (ältester zuerst).
    """
    prev_keys = {(e.day, e.time) for e in previous}
    new = [e for e in current if (e.day, e.time) not in prev_keys]
    # current ist [neuester, ..., ältester] → umkehren für chronologische Reihenfolge
    return list(reversed(new))
