import threading
import tkinter as tk
from tkinter import ttk, scrolledtext
import os
import sys
from dotenv import load_dotenv, set_key

from src.utils.paths import app_dir, is_frozen

ENV_PATH = os.path.join(app_dir(), ".env")
load_dotenv(ENV_PATH)

# Farben
BG        = "#1a1a2e"
BG_CARD   = "#16213e"
BG_INPUT  = "#0f3460"
ACCENT    = "#e94560"
GREEN     = "#4ecca3"
YELLOW    = "#f5a623"
FG        = "#eaeaea"
FG_DIM    = "#8888aa"


class ArkBotApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ARK Discord Bot")
        self.resizable(False, False)
        self.configure(bg=BG)

        self._bot_thread: threading.Thread | None = None
        self._running = False

        self._build_ui()
        self._load_env_into_fields()

    # ------------------------------------------------------------------ UI --

    def _build_ui(self):
        pad = {"padx": 16, "pady": 8}

        # Titel
        tk.Label(self, text="ARK Discord Bot", font=("Segoe UI", 16, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(18, 4))
        tk.Label(self, text="Tribe Log Monitor", font=("Segoe UI", 9),
                 bg=BG, fg=FG_DIM).pack(pady=(0, 12))

        # ── Einstellungen ──
        card = tk.Frame(self, bg=BG_CARD, padx=16, pady=12)
        card.pack(fill="x", padx=20, pady=4)

        self._key_var       = self._field(card, "Activation Key",  0)
        self._channel_var   = self._field(card, "Channel ID",      1)
        self._role_var      = self._field(card, "Ping Role-ID",    2)
        self._interval_var  = self._field(card, "Interval (sec)",  3, default="10")
        self._dc_ping_var   = self._field(card, "Disconnect Ping (User-ID)", 4)

        # ── Region ──
        rcard = tk.Frame(self, bg=BG_CARD, padx=16, pady=12)
        rcard.pack(fill="x", padx=20, pady=4)

        tk.Label(rcard, text="Log-Region", font=("Segoe UI", 9, "bold"),
                 bg=BG_CARD, fg=FG_DIM).grid(row=0, column=0, sticky="w")

        self._region_label = tk.Label(rcard, text="–", font=("Segoe UI", 9),
                                      bg=BG_CARD, fg=GREEN)
        self._region_label.grid(row=0, column=1, sticky="w", padx=12)

        ttk.Button(rcard, text="Select Region",
                   command=self._select_region).grid(row=0, column=2, padx=8)
        ttk.Button(rcard, text="Disconnect-Setup",
                   command=self._select_menu).grid(row=1, column=2, padx=8, pady=(6, 0))

        # ── Status & Buttons ──
        scard = tk.Frame(self, bg=BG_CARD, padx=16, pady=10)
        scard.pack(fill="x", padx=20, pady=4)

        self._status_dot = tk.Label(scard, text="●", font=("Segoe UI", 12),
                                    bg=BG_CARD, fg=ACCENT)
        self._status_dot.pack(side="left")
        self._status_label = tk.Label(scard, text=" Stopped",
                                      font=("Segoe UI", 10), bg=BG_CARD, fg=FG)
        self._status_label.pack(side="left")

        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(pady=8)

        self._start_btn = tk.Button(
            btn_frame, text="▶  Bot Starte", font=("Segoe UI", 10, "bold"),
            bg=GREEN, fg="#111", activebackground="#3ab88e",
            relief="flat", padx=20, pady=6, cursor="hand2",
            command=self._start_bot
        )
        self._start_btn.pack(side="left", padx=6)

        self._stop_btn = tk.Button(
            btn_frame, text="■  Stopp", font=("Segoe UI", 10),
            bg=BG_INPUT, fg=FG, activebackground=ACCENT,
            relief="flat", padx=20, pady=6, cursor="hand2",
            state="disabled", command=self._stop_bot
        )
        self._stop_btn.pack(side="left", padx=6)

        # ── Log-Ausgabe ──
        tk.Label(self, text="Log-Output", font=("Segoe UI", 9),
                 bg=BG, fg=FG_DIM).pack(anchor="w", padx=22)

        self._log_box = scrolledtext.ScrolledText(
            self, width=62, height=14,
            font=("Consolas", 9), bg=BG_CARD, fg=GREEN,
            insertbackground=FG, relief="flat", state="disabled"
        )
        self._log_box.pack(padx=20, pady=(2, 16))

        self._update_region_label()

    def _field(self, parent, label: str, row: int, default: str = "") -> tk.StringVar:
        tk.Label(parent, text=label, font=("Segoe UI", 9),
                 bg=BG_CARD, fg=FG_DIM, width=16, anchor="w"
                 ).grid(row=row, column=0, sticky="w", pady=3)
        var = tk.StringVar(value=default)
        tk.Entry(parent, textvariable=var, font=("Segoe UI", 10),
                 bg=BG_INPUT, fg=FG, insertbackground=FG,
                 relief="flat", width=30
                 ).grid(row=row, column=1, sticky="w", padx=8, pady=3)
        return var

    # --------------------------------------------------------- ENV helpers --

    def _load_env_into_fields(self):
        self._key_var.set(os.getenv("ACTIVATION_KEY", ""))
        self._channel_var.set(os.getenv("DISCORD_CHANNEL_ID", ""))
        self._role_var.set(os.getenv("PING_ROLE_STRUCTURE", ""))
        self._interval_var.set(os.getenv("SCREENSHOT_INTERVAL", "10"))
        self._dc_ping_var.set(os.getenv("DISCONNECT_PING_USER_ID", ""))

    def _save_env_from_fields(self):
        set_key(ENV_PATH, "ACTIVATION_KEY",          self._key_var.get().strip())
        set_key(ENV_PATH, "DISCORD_CHANNEL_ID",      self._channel_var.get().strip())
        set_key(ENV_PATH, "PING_ROLE_STRUCTURE",     self._role_var.get().strip())
        set_key(ENV_PATH, "SCREENSHOT_INTERVAL",     self._interval_var.get().strip())
        set_key(ENV_PATH, "DISCONNECT_PING_USER_ID", self._dc_ping_var.get().strip())

    def _update_region_label(self):
        l = os.getenv("CAPTURE_LEFT",   "?")
        t = os.getenv("CAPTURE_TOP",    "?")
        w = os.getenv("CAPTURE_WIDTH",  "?")
        h = os.getenv("CAPTURE_HEIGHT", "?")
        self._region_label.config(text=f"L:{l}  T:{t}  W:{w}  H:{h}")

    # ---------------------------------------------------- Region auswählen --

    def _select_region(self):
        """Startet den Region-Selektor in eigenem Prozess, aktualisiert danach das Label."""
        self._run_selector("--select-region", after=self._update_region_label)

    def _select_menu(self):
        """Startet den Menü-Referenz-Selektor (für die Disconnect-Erkennung)."""
        self._log("[INFO] Disconnect-Setup: bitte ARK-Hauptmenü zeigen und Element markieren.")
        self._run_selector("--select-menu",
                            after=lambda: self._log("[OK] Disconnect-Referenz gespeichert."))

    def _run_selector(self, flag: str, after=None):
        def run():
            import subprocess
            if is_frozen():
                cmd = [sys.executable, flag]
            else:
                cmd = [sys.executable, "-m", "src.main", flag]
            subprocess.run(cmd)
            load_dotenv(ENV_PATH, override=True)
            if after:
                self.after(0, after)

        threading.Thread(target=run, daemon=True).start()

    # ------------------------------------------------------------ Bot I/O --

    def _log(self, msg: str):
        """Schreibt eine Zeile in die Log-Ausgabe (thread-safe)."""
        def _write():
            self._log_box.config(state="normal")
            self._log_box.insert("end", msg + "\n")
            self._log_box.see("end")
            self._log_box.config(state="disabled")
        self.after(0, _write)

    def _set_status(self, running: bool):
        def _update():
            if running:
                self._status_dot.config(fg=GREEN)
                self._status_label.config(text=" Läuft")
                self._start_btn.config(state="disabled")
                self._stop_btn.config(state="normal")
            else:
                self._status_dot.config(fg=ACCENT)
                self._status_label.config(text=" Gestoppt")
                self._start_btn.config(state="normal")
                self._stop_btn.config(state="disabled")
        self.after(0, _update)

    # ---------------------------------------------------------- Bot Start --

    def _start_bot(self):
        self._save_env_from_fields()
        load_dotenv(override=True)

        self._running = True
        self._set_status(True)
        self._log("[INFO] Bot wird gestartet...")

        self._bot_thread = threading.Thread(target=self._run_bot, daemon=True)
        self._bot_thread.start()

    def _run_bot(self):
        import importlib

        # Log-Funktion patchen damit Output ins GUI-Textfeld geht
        import builtins
        _original_print = builtins.print
        def _gui_print(*args, **kwargs):
            msg = " ".join(str(a) for a in args)
            self._log(msg)
            _original_print(*args, **kwargs)
        builtins.print = _gui_print

        try:
            # Config frisch laden, damit GUI-Änderungen (Channel-ID etc.) greifen
            import src.bot.config as cfg
            importlib.reload(cfg)

            # 1) Aktivierung beim Server (kann beim Aufwachen bis ~1 Min dauern)
            from src.bot.activation import activate, ActivationError
            self._log("[INFO] Aktiviere... (Server startet evtl., bitte bis zu 1 Min. warten)")
            try:
                token = activate(self._key_var.get())
            except ActivationError as e:
                self._log(f"[AKTIVIERUNG FEHLGESCHLAGEN] {e}")
                return
            self._log("[OK] Aktivierung erfolgreich.")

            # 2) Bot starten mit dem erhaltenen Token
            import src.bot.discord_bot as bot_module
            importlib.reload(bot_module)
            bot_module.run(token)

        except Exception as e:
            self._log(f"[FEHLER] {e}")
        finally:
            builtins.print = _original_print
            self._running = False
            self._set_status(False)
            self._log("[INFO] Bot gestoppt.")

    # ---------------------------------------------------------- Bot Stop --

    def _stop_bot(self):
        import src.bot.discord_bot as bot_module
        self._log("[INFO] Bot wird gestoppt...")
        try:
            bot_module.stop()
        except Exception as e:
            self._log(f"[WARN] Stopp: {e}")


def run_app():
    app = ArkBotApp()
    app.mainloop()
