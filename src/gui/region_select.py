"""
Region-Selektor: Screenshot des Bildschirms, Region per Maus aufziehen,
Koordinaten in die .env schreiben.

Wird in einem eigenen Prozess gestartet (eigenes Tk-Fenster), damit es nicht
mit dem Haupt-GUI-Mainloop kollidiert. Im Exe-Modus über `--select-region`.
"""

import os
import tkinter as tk

import mss
import numpy as np
from PIL import Image, ImageTk

from src.utils.paths import app_dir


def save_to_env(left, top, width, height, mode="log"):
    env_path = os.path.join(app_dir(), ".env")
    try:
        with open(env_path, "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        lines = []

    prefix = "MENU" if mode == "menu" else "CAPTURE"
    keys = {
        f"{prefix}_LEFT":   str(left),
        f"{prefix}_TOP":    str(top),
        f"{prefix}_WIDTH":  str(width),
        f"{prefix}_HEIGHT": str(height),
    }

    updated = {k: False for k in keys}
    new_lines = []
    for line in lines:
        written = False
        for key, val in keys.items():
            if line.startswith(f"{key}="):
                new_lines.append(f"{key}={val}\n")
                updated[key] = True
                written = True
                break
        if not written:
            new_lines.append(line)

    for key, val in keys.items():
        if not updated[key]:
            new_lines.append(f"{key}={val}\n")

    with open(env_path, "w") as f:
        f.writelines(new_lines)

    print(f"[OK] Region gespeichert: L={left} T={top} W={width} H={height}")


def save_reference_image(screen_rgb, x0, y0, x1, y1, scale):
    """Speichert den gewählten Ausschnitt als Hauptmenü-Referenzbild (BGR-PNG)."""
    from PIL import Image as _Image
    lx, ly = int(min(x0, x1) / scale), int(min(y0, y1) / scale)
    rx, ry = int(max(x0, x1) / scale), int(max(y0, y1) / scale)
    crop = screen_rgb[ly:ry, lx:rx]
    out = os.path.join(app_dir(), "menu_ref.png")
    # screen_rgb ist RGB → für cv2-Kompatibilität als RGB speichern, cv2.imread liest BGR;
    # daher hier in BGR-Reihenfolge ablegen
    _Image.fromarray(crop[:, :, ::-1]).save(out)
    print(f"[OK] Referenzbild gespeichert: {out}")


def main(mode="log"):
    print("Screenshot wird gemacht...")
    from src.capture.screenshot import get_primary_monitor
    monitor = get_primary_monitor()
    with mss.mss() as sct:
        raw = sct.grab(monitor)
        screen_bgra = np.array(raw)

    screen_rgb = screen_bgra[:, :, :3][:, :, ::-1]  # BGR→RGB
    orig_h, orig_w = screen_rgb.shape[:2]

    max_h = 900
    scale = min(1.0, max_h / orig_h)
    disp_w = int(orig_w * scale)
    disp_h = int(orig_h * scale)

    pil_img = Image.fromarray(screen_rgb).resize((disp_w, disp_h), Image.LANCZOS)

    root = tk.Tk()
    root.title("Menü-Referenz auswählen" if mode == "menu" else "Log-Region auswählen")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    tk_img = ImageTk.PhotoImage(pil_img)
    canvas = tk.Canvas(root, width=disp_w, height=disp_h, cursor="crosshair")
    canvas.pack()
    canvas.create_image(0, 0, anchor="nw", image=tk_img)

    if mode == "menu":
        hint = "Markiere ein markantes Hauptmenü-Element (z.B. JOIN ARK)  |  ENTER = Speichern  |  ESC = Abbrechen"
    else:
        hint = "Ziehe die Log-Region auf  |  ENTER = Speichern  |  ESC = Abbrechen"
    info_label = tk.Label(root, text=hint,
                          bg="#1a1a2e", fg="#4ecca3", font=("Segoe UI", 10))
    info_label.pack(fill="x")

    coord_label = tk.Label(root, text="", bg="#1a1a2e", fg="#eaeaea", font=("Consolas", 9))
    coord_label.pack(fill="x")

    state = {"x0": 0, "y0": 0, "x1": 0, "y1": 0, "rect": None, "done": False}

    def to_real(x, y):
        return (
            int(x / scale) + monitor["left"],
            int(y / scale) + monitor["top"],
        )

    def on_press(e):
        state["x0"], state["y0"] = e.x, e.y
        state["done"] = False
        if state["rect"]:
            canvas.delete(state["rect"])

    def on_drag(e):
        if state["rect"]:
            canvas.delete(state["rect"])
        state["rect"] = canvas.create_rectangle(
            state["x0"], state["y0"], e.x, e.y,
            outline="#e94560", width=2
        )
        rl, rt = to_real(min(state["x0"], e.x), min(state["y0"], e.y))
        rw = int(abs(e.x - state["x0"]) / scale)
        rh = int(abs(e.y - state["y0"]) / scale)
        coord_label.config(text=f"  L:{rl}  T:{rt}  W:{rw}  H:{rh}")

    def on_release(e):
        state["x1"], state["y1"] = e.x, e.y
        state["done"] = True

    def on_enter(e=None):
        if not state["done"]:
            return
        x1, y1 = min(state["x0"], state["x1"]), min(state["y0"], state["y1"])
        x2, y2 = max(state["x0"], state["x1"]), max(state["y0"], state["y1"])
        # RELATIV zum Hauptmonitor speichern (Screenshot war monitors[1]),
        # damit Monitor-Anordnungswechsel die Region nicht verschieben.
        rl = int(x1 / scale)
        rt = int(y1 / scale)
        rw = int((x2 - x1) / scale)
        rh = int((y2 - y1) / scale)
        save_to_env(rl, rt, rw, rh, mode=mode)
        if mode == "menu":
            save_reference_image(screen_rgb, x1, y1, x2, y2, scale)
        root.destroy()

    def on_esc(e=None):
        print("Abgebrochen.")
        root.destroy()

    canvas.bind("<ButtonPress-1>",   on_press)
    canvas.bind("<B1-Motion>",       on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    root.bind("<Return>", on_enter)
    root.bind("<Escape>", on_esc)
    root.protocol("WM_DELETE_WINDOW", on_esc)

    root.mainloop()


if __name__ == "__main__":
    main()
