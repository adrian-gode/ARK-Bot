"""
Admin-Werkzeug zum Verwalten der Aktivierungs-Keys.
Spricht den Server über HTTP an – funktioniert lokal UND gegen Render.

Beispiele:
  python admin_cli.py --secret DEIN_SECRET create --label "Max"
  python admin_cli.py --secret DEIN_SECRET list
  python admin_cli.py --secret DEIN_SECRET revoke ARKB-XXXX-XXXX-XXXX
  python admin_cli.py --secret DEIN_SECRET reset  ARKB-XXXX-XXXX-XXXX

Gegen Render:
  python admin_cli.py --url https://dein-server.onrender.com --secret ... list
"""

import argparse
import requests


def main():
    p = argparse.ArgumentParser(description="ARK Bot Key-Verwaltung")
    p.add_argument("--url", default="http://localhost:8000", help="Server-URL")
    p.add_argument("--secret", required=True, help="ADMIN_SECRET des Servers")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create", help="Neuen Key erzeugen")
    c.add_argument("--label", default="", help="Notiz, z.B. Name des Users")

    sub.add_parser("list", help="Alle Keys anzeigen")

    r = sub.add_parser("revoke", help="Key sperren")
    r.add_argument("key")

    rs = sub.add_parser("reset", help="Maschinen-Bindung aufheben")
    rs.add_argument("key")

    args = p.parse_args()
    headers = {"X-Admin-Secret": args.secret}

    try:
        if args.cmd == "create":
            resp = requests.post(f"{args.url}/admin/keys",
                                 json={"label": args.label}, headers=headers, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            print(f"Neuer Key: {data['key']}   (Label: {data['label'] or '-'})")

        elif args.cmd == "list":
            resp = requests.get(f"{args.url}/admin/keys", headers=headers, timeout=15)
            resp.raise_for_status()
            keys = resp.json()
            if not keys:
                print("(keine Keys vorhanden)")
                return
            for k in keys:
                machine = k["machine_id"] or "-"
                print(f"{k['key']} | {k['status']:7} | PC: {machine[:16]:16} "
                      f"| {k['label'] or '-':12} | zuletzt: {k['last_seen'] or '-'}")

        elif args.cmd == "revoke":
            resp = requests.post(f"{args.url}/admin/keys/{args.key}/revoke",
                                 headers=headers, timeout=15)
            resp.raise_for_status()
            print(f"Key {args.key} gesperrt.")

        elif args.cmd == "reset":
            resp = requests.post(f"{args.url}/admin/keys/{args.key}/reset",
                                 headers=headers, timeout=15)
            resp.raise_for_status()
            print(f"Maschinen-Bindung von {args.key} aufgehoben.")

    except requests.HTTPError as e:
        print(f"[FEHLER] {e.response.status_code}: {e.response.text}")
    except requests.RequestException as e:
        print(f"[FEHLER] Verbindung: {e}")


if __name__ == "__main__":
    main()
