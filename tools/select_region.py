"""
Hilfsskript zum Ermitteln der Log-Capture-Region.

Steuerung:
  - Linke Maustaste gedrückt halten + ziehen → Region auswählen
  - Loslassen → Koordinaten werden angezeigt und in .env geschrieben
  - ESC → Beenden ohne zu speichern
"""

import mss
import mss.tools
import cv2
import numpy as np

_drawing = False
_start_x = _start_y = _end_x = _end_y = 0
_selection_done = False


def mouse_callback(event, x, y, flags, param):
    global _drawing, _start_x, _start_y, _end_x, _end_y, _selection_done

    if event == cv2.EVENT_LBUTTONDOWN:
        _drawing = True
        _start_x, _start_y = x, y
        _end_x, _end_y = x, y
        _selection_done = False

    elif event == cv2.EVENT_MOUSEMOVE and _drawing:
        _end_x, _end_y = x, y

    elif event == cv2.EVENT_LBUTTONUP:
        _drawing = False
        _end_x, _end_y = x, y
        _selection_done = True


def save_to_env(left, top, width, height):
    env_path = ".env"
    try:
        with open(env_path, "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        lines = []

    keys = {
        "CAPTURE_LEFT": str(left),
        "CAPTURE_TOP": str(top),
        "CAPTURE_WIDTH": str(width),
        "CAPTURE_HEIGHT": str(height),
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

    print(f"[OK] Werte in .env gespeichert.")


def main():
    print("Mache Screenshot des gesamten Bildschirms...")
    with mss.mss() as sct:
        monitor = sct.monitors[1]  # Primärmonitor
        raw = sct.grab(monitor)
        screen = np.array(raw)[:, :, :3]

    # Skalierung falls der Screen sehr groß ist (z.B. 4K)
    max_display_height = 900
    h, w = screen.shape[:2]
    scale = min(1.0, max_display_height / h)
    display = cv2.resize(screen, (int(w * scale), int(h * scale)))
    display_original = display.copy()

    cv2.namedWindow("Region auswählen", cv2.WINDOW_NORMAL)
    cv2.setMouseCallback("Region auswählen", mouse_callback)

    print("Ziehe mit der Maus die Log-Region auf. ESC = Abbrechen.")

    while True:
        frame = display_original.copy()

        if _drawing or _selection_done:
            x1, y1 = min(_start_x, _end_x), min(_start_y, _end_y)
            x2, y2 = max(_start_x, _end_x), max(_start_y, _end_y)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

            # Koordinaten in Originalauflösung umrechnen
            real_left   = int(x1 / scale) + monitor["left"]
            real_top    = int(y1 / scale) + monitor["top"]
            real_width  = int((x2 - x1) / scale)
            real_height = int((y2 - y1) / scale)

            label = f"L:{real_left} T:{real_top} W:{real_width} H:{real_height}"
            cv2.putText(frame, label, (x1, max(y1 - 8, 14)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)

        if _selection_done:
            x1, y1 = min(_start_x, _end_x), min(_start_y, _end_y)
            x2, y2 = max(_start_x, _end_x), max(_start_y, _end_y)
            real_left   = int(x1 / scale) + monitor["left"]
            real_top    = int(y1 / scale) + monitor["top"]
            real_width  = int((x2 - x1) / scale)
            real_height = int((y2 - y1) / scale)

            print("\n--- Ausgewählte Region ---")
            print(f"  CAPTURE_LEFT   = {real_left}")
            print(f"  CAPTURE_TOP    = {real_top}")
            print(f"  CAPTURE_WIDTH  = {real_width}")
            print(f"  CAPTURE_HEIGHT = {real_height}")
            print("\nDrücke ENTER um in .env zu speichern, ESC um abzubrechen.")

            key = cv2.waitKey(0)
            if key == 13:  # ENTER
                save_to_env(real_left, real_top, real_width, real_height)
                break
            elif key == 27:  # ESC
                print("Abgebrochen.")
                break

        cv2.imshow("Region auswählen", frame)
        key = cv2.waitKey(1)
        if key == 27:
            print("Abgebrochen.")
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
