"""
Speicher-Schicht für Aktivierungs-Keys (SQLAlchemy Core).

Funktioniert mit demselben Code für:
  - lokal:  SQLite   (DATABASE_URL=sqlite:///keys.db, Standard)
  - Render: Postgres (DATABASE_URL=postgresql://... von Neon/Supabase)
"""

import os
from datetime import datetime, timezone

from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///keys.db")

# Neon/Heroku liefern teils "postgres://" – SQLAlchemy braucht "postgresql://"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# pool_pre_ping: fängt von Neon geschlossene Idle-Verbindungen ab
engine = create_engine(DATABASE_URL, pool_pre_ping=True)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db() -> None:
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS keys (
                key          TEXT PRIMARY KEY,
                label        TEXT DEFAULT '',
                status       TEXT NOT NULL DEFAULT 'active',
                machine_id   TEXT,
                created_at   TEXT NOT NULL,
                activated_at TEXT,
                last_seen    TEXT
            )
        """))


def add_key(key: str, label: str = "") -> None:
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO keys (key, label, status, created_at) "
                 "VALUES (:key, :label, 'active', :now)"),
            {"key": key, "label": label, "now": _now()},
        )


def get_key(key: str) -> dict | None:
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM keys WHERE key = :key"), {"key": key}
        ).mappings().first()
        return dict(row) if row else None


def list_keys() -> list[dict]:
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM keys ORDER BY created_at DESC")
        ).mappings().all()
        return [dict(r) for r in rows]


def set_status(key: str, status: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE keys SET status = :status WHERE key = :key"),
            {"status": status, "key": key},
        )


def bind_machine(key: str, machine_id: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE keys SET machine_id = :mid, activated_at = :now WHERE key = :key"),
            {"mid": machine_id, "now": _now(), "key": key},
        )


def reset_machine(key: str) -> None:
    """Hebt die Maschinen-Bindung auf (z.B. wenn der User einen neuen PC hat)."""
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE keys SET machine_id = NULL, activated_at = NULL WHERE key = :key"),
            {"key": key},
        )


def touch(key: str) -> None:
    """Aktualisiert den 'zuletzt gesehen'-Zeitstempel."""
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE keys SET last_seen = :now WHERE key = :key"),
            {"now": _now(), "key": key},
        )
