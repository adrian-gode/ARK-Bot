"""
Aktivierungsserver (FastAPI).

Aufgaben:
  - Aktivierungs-Keys prüfen
  - Maschinen an Keys binden (1 Key = 1 PC)
  - Discord-Token NUR bei gültiger Aktivierung herausgeben
  - Admin-Endpunkte zum Key-Verwalten (durch Secret geschützt)

Start lokal:
  uvicorn app:app --reload
"""

import os
import secrets

from dotenv import load_dotenv
load_dotenv()  # lokal: .env laden; auf Render: tut nichts (Env direkt gesetzt)

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

import db

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "")

# Alphabet ohne verwechselbare Zeichen (kein O/0, I/1)
_KEY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

app = FastAPI(title="ARK Bot Activation Server")
db.init_db()


# ---------------------------------------------------------------- Modelle --

class ActivateRequest(BaseModel):
    key: str
    machine_id: str


class CreateKeyRequest(BaseModel):
    label: str = ""


# ---------------------------------------------------------------- Public --

@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/activate")
def activate(req: ActivateRequest):
    """
    Prüft den Key + Maschinenbindung und gibt bei Erfolg das Token zurück.
    Wird vom Client bei jedem Start aufgerufen.
    """
    key = req.key.strip().upper()
    rec = db.get_key(key)

    if not rec:
        raise HTTPException(status_code=403, detail="invalid_key")

    if rec["status"] != "active":
        raise HTTPException(status_code=403, detail="revoked")

    bound = rec["machine_id"]
    if bound:
        if bound != req.machine_id:
            raise HTTPException(status_code=403, detail="wrong_machine")
    else:
        # Erste Aktivierung → Maschine binden
        db.bind_machine(key, req.machine_id)

    db.touch(key)

    if not DISCORD_TOKEN:
        # Server falsch konfiguriert
        raise HTTPException(status_code=500, detail="server_token_missing")

    return {"ok": True, "token": DISCORD_TOKEN}


# ----------------------------------------------------------------- Admin --

def _check_admin(secret: str) -> None:
    # Als Bytes vergleichen, damit auch Nicht-ASCII-Zeichen (z.B. ö) im Secret erlaubt sind
    if not ADMIN_SECRET or not secrets.compare_digest(secret.encode(), ADMIN_SECRET.encode()):
        raise HTTPException(status_code=401, detail="unauthorized")


def _generate_key() -> str:
    parts = ["".join(secrets.choice(_KEY_ALPHABET) for _ in range(4)) for _ in range(3)]
    return "ARKB-" + "-".join(parts)


@app.post("/admin/keys")
def create_key(req: CreateKeyRequest, x_admin_secret: str = Header(default="")):
    _check_admin(x_admin_secret)
    key = _generate_key()
    db.add_key(key, req.label)
    return {"key": key, "label": req.label}


@app.get("/admin/keys")
def list_keys(x_admin_secret: str = Header(default="")):
    _check_admin(x_admin_secret)
    return db.list_keys()


@app.post("/admin/keys/{key}/revoke")
def revoke_key(key: str, x_admin_secret: str = Header(default="")):
    _check_admin(x_admin_secret)
    if not db.get_key(key):
        raise HTTPException(status_code=404, detail="not_found")
    db.set_status(key, "revoked")
    return {"ok": True}


@app.post("/admin/keys/{key}/reset")
def reset_key(key: str, x_admin_secret: str = Header(default="")):
    """Hebt die Maschinen-Bindung auf (neuer PC des Users)."""
    _check_admin(x_admin_secret)
    if not db.get_key(key):
        raise HTTPException(status_code=404, detail="not_found")
    db.reset_machine(key)
    return {"ok": True}
