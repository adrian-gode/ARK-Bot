# ARK Bot – Aktivierungsserver

Prüft Aktivierungs-Keys, bindet sie an einen PC und gibt das geteilte
Discord-Token nur bei gültiger Aktivierung heraus.

## Lokal starten

```bash
cd server
pip install -r requirements.txt
copy .env.example .env        # Werte eintragen (DISCORD_TOKEN, ADMIN_SECRET)
uvicorn app:app --reload
```

Server läuft dann auf http://localhost:8000

## Keys verwalten (Admin-CLI)

```bash
python admin_cli.py --secret DEIN_ADMIN_SECRET create --label "Max"
python admin_cli.py --secret DEIN_ADMIN_SECRET list
python admin_cli.py --secret DEIN_ADMIN_SECRET revoke ARKB-XXXX-XXXX-XXXX
python admin_cli.py --secret DEIN_ADMIN_SECRET reset  ARKB-XXXX-XXXX-XXXX
```

Gegen den Live-Server: `--url https://dein-server.onrender.com` ergänzen.

## API

| Endpoint | Zweck |
|---|---|
| `POST /activate` | `{key, machine_id}` → prüft & bindet → gibt Token zurück |
| `POST /admin/keys` | Key erzeugen (Header `X-Admin-Secret`) |
| `GET /admin/keys` | Alle Keys auflisten |
| `POST /admin/keys/{key}/revoke` | Key sperren |
| `POST /admin/keys/{key}/reset` | Maschinen-Bindung aufheben |

## Deploy auf Render

1. Neuen **Web Service** anlegen, Repo verbinden
2. **Root Directory:** `server`
3. **Build Command:** `pip install -r requirements.txt`
4. **Start Command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
5. **Environment Variables:** `DISCORD_TOKEN`, `ADMIN_SECRET`

### ⚠️ Wichtig: Datenspeicherung (Persistenz)

Das aktuelle Setup nutzt **SQLite** (`keys.db`). Auf Renders kostenlosem Tier
ist das Dateisystem **flüchtig** – bei jedem Neustart/Deploy gehen alle Keys und
Maschinen-Bindungen verloren. Für den Dauerbetrieb daher eine der Optionen:

- **Externe Postgres-DB** (z.B. Neon oder Supabase, beide dauerhaft gratis) –
  empfohlen. Erfordert eine kleine Umstellung der `db.py`.
- **Render Persistent Disk** – nur auf kostenpflichtigem Tier.

→ Vor dem produktiven Deploy klären wir gemeinsam, welche Variante du willst.
